from extensions import db
from models import utc_now
from models.exchange_request import ExchangeRequest
from models.negotiation import Negotiation
from services.notification_service import create_notification
from services.stock_reservation import reserve_stock_for_request
from services.transaction_service import create_transaction_for_confirmed_request
from utils.helpers import log_activity


def submit_counter_offer(
    exchange_request: ExchangeRequest,
    sender_user,
    offered_price: float,
    proposed_quantity: int = None,
    message: str = None,
) -> Negotiation:
    """Post a counter-offer price (and optional quantity) inside an active negotiation."""
    if sender_user.id not in (exchange_request.buyer_id, exchange_request.seller_id):
        raise PermissionError("Only the buyer or seller involved may negotiate.")
    if exchange_request.status not in ("pending", "negotiating"):
        raise ValueError("Negotiation is closed for this exchange request.")
    if offered_price <= 0:
        raise ValueError("Counter-offer price must be greater than zero.")

    qty = proposed_quantity or exchange_request.requested_quantity
    if qty <= 0 or qty > exchange_request.listing.quantity:
        raise ValueError(
            f"Proposed quantity ({qty}) must be between 1 and {exchange_request.listing.quantity}."
        )

    now = utc_now()
    for prev in exchange_request.negotiations:
        if prev.status == "pending":
            prev.status = "countered"
            prev.responded_at = now

    offer = Negotiation(
        request_id=exchange_request.id,
        sender_id=sender_user.id,
        offered_price=offered_price,
        proposed_quantity=qty,
        message=message.strip() if message else None,
        status="pending",
    )
    db.session.add(offer)

    exchange_request.offered_price = offered_price
    exchange_request.requested_quantity = qty
    exchange_request.status = "negotiating"

    recipient_id = (
        exchange_request.buyer_id
        if sender_user.id == exchange_request.seller_id
        else exchange_request.seller_id
    )
    sender_label = sender_user.business.business_name if sender_user.business else sender_user.name
    create_notification(
        user_id=recipient_id,
        title="New Counter-Offer Received",
        message=f"{sender_label} proposed ₹{offered_price:g}/unit for {qty} units ({exchange_request.reference_code}).",
        category="negotiation",
        link_url=f"/negotiations/{exchange_request.id}",
    )
    log_activity(
        sender_user.id,
        "Submitted counter-offer",
        entity_type="negotiation",
        entity_id=exchange_request.id,
        details=f"{exchange_request.reference_code}: ₹{offered_price}/unit for {qty} units",
    )
    db.session.commit()
    return offer


def accept_offer(negotiation: Negotiation, accepting_user) -> ExchangeRequest:
    """Accept a pending counter-offer, atomically reserving stock and confirming the deal."""
    req = negotiation.exchange_request
    if accepting_user.id not in (req.buyer_id, req.seller_id):
        raise PermissionError("You are not a party to this negotiation.")
    if negotiation.sender_id == accepting_user.id:
        raise ValueError("You cannot accept your own offer; wait for the counterparty to respond.")
    if negotiation.status != "pending":
        raise ValueError("This offer is no longer open for acceptance.")
    if req.status not in ("pending", "negotiating"):
        raise ValueError("This exchange request is already closed.")

    if negotiation.proposed_quantity:
        req.requested_quantity = negotiation.proposed_quantity
    req.offered_price = negotiation.offered_price
    req.agreed_price = negotiation.offered_price

    reserve_stock_for_request(req, accepting_user.id)

    negotiation.status = "accepted"
    negotiation.responded_at = utc_now()
    req.status = "confirmed"

    txn = create_transaction_for_confirmed_request(req)

    create_notification(
        user_id=negotiation.sender_id,
        title="Offer Accepted!",
        message=f"Your offer of ₹{req.agreed_price:g}/unit for {req.requested_quantity} units was accepted (Total ₹{txn.total_amount:,.2f}).",
        category="exchange",
        link_url=f"/transactions/{txn.id}",
    )
    log_activity(
        accepting_user.id,
        "Accepted negotiation offer",
        entity_type="exchange_request",
        entity_id=req.id,
        details=f"{req.reference_code} confirmed at ₹{req.agreed_price}/unit (Total ₹{txn.total_amount})",
    )
    db.session.commit()
    return req


def decline_offer(negotiation: Negotiation, declining_user, message: str = None) -> ExchangeRequest:
    """Decline a pending counter-offer and close the request."""
    req = negotiation.exchange_request
    if declining_user.id not in (req.buyer_id, req.seller_id):
        raise PermissionError("You are not a party to this negotiation.")
    if negotiation.sender_id == declining_user.id:
        raise ValueError("Cannot decline your own offer; cancel the request instead.")
    if negotiation.status != "pending":
        raise ValueError("Offer is no longer pending.")

    negotiation.status = "rejected"
    negotiation.responded_at = utc_now()
    req.status = "cancelled" if declining_user.id == req.buyer_id else "rejected"

    create_notification(
        user_id=negotiation.sender_id,
        title="Offer Declined",
        message=f"Offer on {req.reference_code} was declined." + (f" Note: {message}" if message else ""),
        category="negotiation",
        link_url=f"/exchanges/{req.id}",
    )
    log_activity(
        declining_user.id,
        "Declined negotiation offer",
        entity_type="exchange_request",
        entity_id=req.id,
        details=message or "Declined",
    )
    db.session.commit()
    return req



def summarize_negotiation_history(offers: list) -> dict:
    """Count total, pending, and countered offers and compute spread across price proposals."""
    prices = [float(o.offered_price) for o in offers if getattr(o, "offered_price", None)]
    pending = sum(1 for o in offers if getattr(o, "status", "") == "pending")
    return {
        "total_offers": len(offers),
        "pending_offers": pending,
        "min_offered_price": round(min(prices), 2) if prices else 0.0,
        "max_offered_price": round(max(prices), 2) if prices else 0.0,
    }



def has_active_counter_offer(offers: list) -> bool:
    """Return True when at least one pending counter-offer awaits counterparty response."""
    return any(getattr(o, "status", "") == "pending" for o in offers)
