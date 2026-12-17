from extensions import db
from models import utc_now
from models.exchange_request import ExchangeRequest
from models.listing import Listing
from models.negotiation import Negotiation
from services.notification_service import create_notification
from services.stock_reservation import release_stock_reservation, reserve_stock_for_request
from services.transaction_service import create_transaction_for_confirmed_request
from utils.helpers import generate_code, log_activity


def create_exchange_request(
    listing: Listing,
    buyer_user,
    requested_quantity: int,
    offered_price: float,
    message: str = None,
    delivery_preference: str = "Buyer Pickup",
    expected_by_date=None,
) -> ExchangeRequest:
    """Create a buyer exchange request and seed the opening negotiation offer."""
    seller_business = listing.business
    if not seller_business:
        raise ValueError("Listing does not have an associated seller business.")
    if seller_business.owner_id == buyer_user.id:
        raise ValueError("You cannot submit an exchange request for your own listing.")
    if listing.status != "active":
        raise ValueError("This listing is not currently active.")
    if requested_quantity < listing.min_order_quantity:
        raise ValueError(f"Minimum order quantity for this listing is {listing.min_order_quantity}.")
    if requested_quantity > listing.quantity:
        raise ValueError(
            f"Requested quantity ({requested_quantity}) exceeds available stock ({listing.quantity})."
        )
    if offered_price <= 0:
        raise ValueError("Offered unit price must be greater than zero.")

    req = ExchangeRequest(
        reference_code=generate_code("EXC", 6),
        listing_id=listing.id,
        buyer_id=buyer_user.id,
        buyer_business_id=buyer_user.business.id if buyer_user.business else None,
        seller_id=seller_business.owner_id,
        seller_business_id=seller_business.id,
        requested_quantity=requested_quantity,
        offered_price=offered_price,
        message=message.strip() if message else None,
        delivery_preference=delivery_preference or "Buyer Pickup",
        expected_by_date=expected_by_date,
        status="pending",
    )
    db.session.add(req)
    db.session.flush()

    initial_offer = Negotiation(
        request_id=req.id,
        sender_id=buyer_user.id,
        offered_price=offered_price,
        proposed_quantity=requested_quantity,
        message=message.strip() if message else f"Initial request for {requested_quantity} units at ₹{offered_price:g}/unit.",
        status="pending",
    )
    db.session.add(initial_offer)

    buyer_name = buyer_user.business.business_name if buyer_user.business else buyer_user.name
    create_notification(
        user_id=req.seller_id,
        title="New Exchange Request",
        message=f"{buyer_name} requested {requested_quantity} {listing.product.unit} of {listing.product.product_name} at ₹{offered_price:g}/unit.",
        category="exchange",
        link_url=f"/exchanges/{req.id}",
    )
    log_activity(
        buyer_user.id,
        "Submitted exchange request",
        entity_type="exchange_request",
        entity_id=req.id,
        details=f"{req.reference_code}: {requested_quantity} @ ₹{offered_price}",
    )
    db.session.commit()
    return req


def accept_request_directly(exchange_request: ExchangeRequest, seller_user) -> ExchangeRequest:
    """Seller accepts the buyer's current terms, reserving stock and confirming the trade."""
    if exchange_request.seller_id != seller_user.id and not seller_user.is_admin:
        raise PermissionError("Only the seller can accept this request.")
    if exchange_request.status not in ("pending", "negotiating"):
        raise ValueError("Only open requests can be accepted.")

    now = utc_now()
    for offer in exchange_request.negotiations:
        if offer.status == "pending":
            offer.status = "accepted"
            offer.responded_at = now
            exchange_request.offered_price = offer.offered_price
            if offer.proposed_quantity:
                exchange_request.requested_quantity = offer.proposed_quantity

    exchange_request.agreed_price = exchange_request.offered_price
    reserve_stock_for_request(exchange_request, seller_user.id)
    exchange_request.status = "confirmed"
    txn = create_transaction_for_confirmed_request(exchange_request)

    create_notification(
        user_id=exchange_request.buyer_id,
        title="Exchange Confirmed",
        message=f"Seller confirmed {exchange_request.requested_quantity} units at ₹{exchange_request.agreed_price:g}/unit (Total ₹{txn.total_amount:,.2f}).",
        category="exchange",
        link_url=f"/transactions/{txn.id}",
    )
    log_activity(
        seller_user.id,
        "Accepted exchange request",
        entity_type="exchange_request",
        entity_id=exchange_request.id,
        details=f"Confirmed {exchange_request.reference_code} @ ₹{exchange_request.agreed_price}",
    )
    db.session.commit()
    return exchange_request


def reject_request(exchange_request: ExchangeRequest, seller_user, reason: str = None) -> ExchangeRequest:
    """Seller declines an open exchange request."""
    if exchange_request.seller_id != seller_user.id and not seller_user.is_admin:
        raise PermissionError("Only the seller can reject this request.")
    if exchange_request.status not in ("pending", "negotiating"):
        raise ValueError("Only open requests can be rejected.")

    now = utc_now()
    for offer in exchange_request.negotiations:
        if offer.status == "pending":
            offer.status = "rejected"
            offer.responded_at = now

    exchange_request.status = "rejected"
    create_notification(
        user_id=exchange_request.buyer_id,
        title="Request Declined",
        message=f"Request {exchange_request.reference_code} was declined by the seller." + (f" Note: {reason}" if reason else ""),
        category="exchange",
        link_url=f"/exchanges/{exchange_request.id}",
    )
    log_activity(
        seller_user.id,
        "Rejected exchange request",
        entity_type="exchange_request",
        entity_id=exchange_request.id,
        details=reason or "Declined by seller",
    )
    db.session.commit()
    return exchange_request


def cancel_request(exchange_request: ExchangeRequest, actor_user, reason: str = None) -> ExchangeRequest:
    """Cancel an open or confirmed request; releases reserved inventory if previously confirmed."""
    if actor_user.id not in (exchange_request.buyer_id, exchange_request.seller_id) and not actor_user.is_admin:
        raise PermissionError("You are not allowed to cancel this request.")
    if exchange_request.status in ("completed", "cancelled", "rejected", "expired"):
        raise ValueError(f"Request is already '{exchange_request.status}'.")

    was_confirmed = exchange_request.status == "confirmed"
    if was_confirmed:
        release_stock_reservation(exchange_request, actor_user.id, reason="cancelled")
        if exchange_request.transaction:
            exchange_request.transaction.status = "cancelled"
            exchange_request.transaction.cancelled_at = utc_now()
            exchange_request.transaction.notes = reason or "Cancelled before completion."

    now = utc_now()
    for offer in exchange_request.negotiations:
        if offer.status == "pending":
            offer.status = "superseded"
            offer.responded_at = now

    exchange_request.status = "cancelled"
    other_id = (
        exchange_request.seller_id
        if actor_user.id == exchange_request.buyer_id
        else exchange_request.buyer_id
    )
    create_notification(
        user_id=other_id,
        title="Exchange Request Cancelled",
        message=f"Exchange {exchange_request.reference_code} was cancelled."
        + (" Reserved stock was restored." if was_confirmed else ""),
        category="exchange",
        link_url=f"/exchanges/{exchange_request.id}",
    )
    log_activity(
        actor_user.id,
        "Cancelled exchange request",
        entity_type="exchange_request",
        entity_id=exchange_request.id,
        details=reason or "Cancelled",
    )
    db.session.commit()
    return exchange_request
