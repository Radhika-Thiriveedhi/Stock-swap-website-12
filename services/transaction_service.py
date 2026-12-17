from extensions import db
from models import utc_now
from models.exchange_request import ExchangeRequest
from models.transaction import Transaction
from services.notification_service import create_notification
from services.stock_reservation import finalize_reserved_stock, release_stock_reservation
from utils.helpers import generate_code, log_activity


def create_transaction_for_confirmed_request(exchange_request: ExchangeRequest) -> Transaction:
    """Create or return the official Transaction record once an exchange is confirmed."""
    if exchange_request.transaction:
        return exchange_request.transaction

    agreed_price = exchange_request.agreed_price or exchange_request.offered_price
    qty = exchange_request.requested_quantity
    total = round(qty * agreed_price, 2)

    txn = Transaction(
        transaction_code=generate_code("TXN", 6),
        request_id=exchange_request.id,
        seller_id=exchange_request.seller_id,
        buyer_id=exchange_request.buyer_id,
        seller_business_id=exchange_request.seller_business_id,
        buyer_business_id=exchange_request.buyer_business_id,
        listing_id=exchange_request.listing_id,
        final_quantity=qty,
        final_price=agreed_price,
        total_amount=total,
        status="confirmed",
        confirmed_at=utc_now(),
    )
    db.session.add(txn)
    db.session.flush()
    log_activity(
        exchange_request.seller_id,
        "Confirmed exchange transaction",
        entity_type="transaction",
        entity_id=txn.id,
        details=f"{txn.transaction_code}: {qty} units @ ₹{agreed_price} = ₹{total}",
    )
    return txn


def advance_transaction_status(
    transaction: Transaction,
    new_status: str,
    actor_user,
    notes: str = None,
) -> Transaction:
    """Transition a confirmed transaction through dispatch, completion, or cancellation."""
    if actor_user.id not in (transaction.buyer_id, transaction.seller_id) and not actor_user.is_admin:
        raise PermissionError("You are not authorized to update this transaction.")

    current = transaction.status
    req = transaction.exchange_request

    if new_status == "in_transit":
        if current != "confirmed":
            raise ValueError("Only confirmed transactions can be marked in transit.")
        if actor_user.id != transaction.seller_id and not actor_user.is_admin:
            raise PermissionError("Only the seller can mark stock as dispatched.")
        transaction.status = "in_transit"
        if notes:
            transaction.notes = notes
        create_notification(
            user_id=transaction.buyer_id,
            title="Order Dispatched",
            message=f"Stock for {transaction.transaction_code} has been dispatched by seller.",
            category="exchange",
            link_url=f"/transactions/{transaction.id}",
        )

    elif new_status == "completed":
        if current not in ("confirmed", "in_transit"):
            raise ValueError("Only confirmed or in-transit transactions can be completed.")
        finalize_reserved_stock(req, actor_user.id)
        transaction.status = "completed"
        transaction.completed_at = utc_now()
        req.status = "completed"
        if notes:
            transaction.notes = notes
        other_id = transaction.seller_id if actor_user.id == transaction.buyer_id else transaction.buyer_id
        create_notification(
            user_id=other_id,
            title="Exchange Completed",
            message=f"Transaction {transaction.transaction_code} ({transaction.final_quantity} units, ₹{transaction.total_amount:,.2f}) is marked completed.",
            category="exchange",
            link_url=f"/transactions/{transaction.id}",
        )

    elif new_status == "cancelled":
        if current in ("completed", "cancelled"):
            raise ValueError(f"Transaction already '{current}' and cannot be cancelled.")
        release_stock_reservation(req, actor_user.id, reason="transaction cancelled")
        transaction.status = "cancelled"
        transaction.cancelled_at = utc_now()
        req.status = "cancelled"
        if notes:
            transaction.notes = notes
        other_id = transaction.seller_id if actor_user.id == transaction.buyer_id else transaction.buyer_id
        create_notification(
            user_id=other_id,
            title="Exchange Cancelled",
            message=f"Transaction {transaction.transaction_code} was cancelled and reserved stock was released.",
            category="exchange",
            link_url=f"/transactions/{transaction.id}",
        )
    else:
        raise ValueError(f"Unsupported transaction status '{new_status}'.")

    log_activity(
        actor_user.id,
        f"Updated transaction to {new_status}",
        entity_type="transaction",
        entity_id=transaction.id,
        details=f"{transaction.transaction_code} -> {new_status}",
    )
    db.session.commit()
    return transaction



def summarize_transaction_totals(txns: list) -> dict:
    """Aggregate completed, in-transit, and confirmed transaction totals."""
    active = [t for t in txns if t.status in ("confirmed", "in_transit", "completed")]
    return {
        "total_records": len(txns),
        "active_deals": len(active),
        "total_units": sum(t.final_quantity for t in active),
        "total_volume": round(sum(t.total_amount for t in active), 2),
    }
