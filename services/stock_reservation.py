from datetime import timedelta

from sqlalchemy import update

from extensions import db
from models import utc_now
from models.exchange_request import ExchangeRequest
from models.inventory import Inventory, InventoryMovement
from models.listing import Listing
from services.notification_service import create_notification
from utils.helpers import log_activity


def reserve_stock_for_request(
    exchange_request: ExchangeRequest,
    actor_id: int,
    hold_hours: int = 48,
) -> Inventory:
    """
    Atomically reserve stock when an exchange request is confirmed.

    Uses a conditional SQL UPDATE on available_quantity to prevent two concurrent
    buyers from reserving the same physical inventory units.
    """
    if exchange_request.reserved_at is not None:
        raise ValueError("Stock has already been reserved for this exchange request.")

    listing = db.session.get(Listing, exchange_request.listing_id)
    if not listing:
        raise ValueError("Associated listing no longer exists.")

    qty = exchange_request.requested_quantity
    if qty <= 0:
        raise ValueError("Requested quantity must be positive.")
    if listing.status not in ("active", "paused"):
        raise ValueError(f"Listing is currently '{listing.status}' and cannot reserve stock.")
    if listing.quantity < qty:
        raise ValueError(
            f"Insufficient listing stock: requested {qty}, only {listing.quantity} remaining."
        )

    stmt = (
        update(Inventory)
        .where(Inventory.id == listing.inventory_id, Inventory.available_quantity >= qty)
        .values(
            available_quantity=Inventory.available_quantity - qty,
            reserved_quantity=Inventory.reserved_quantity + qty,
        )
    )
    result = db.session.execute(stmt)
    if result.rowcount != 1:
        raise ValueError("Insufficient available inventory to complete reservation.")

    inventory = db.session.get(Inventory, listing.inventory_id)
    db.session.refresh(inventory)

    listing.quantity -= qty
    if listing.quantity <= 0:
        listing.quantity = 0
        listing.status = "sold_out"

    now = utc_now()
    exchange_request.reserved_at = now
    exchange_request.expires_at = now + timedelta(hours=hold_hours)

    movement = InventoryMovement(
        inventory_id=inventory.id,
        actor_id=actor_id,
        movement_type="reserved",
        quantity_delta=-qty,
        available_after=inventory.available_quantity,
        reserved_after=inventory.reserved_quantity,
        reference=exchange_request.reference_code,
        note=f"Reserved {qty} units for request {exchange_request.reference_code}",
    )
    db.session.add(movement)
    log_activity(
        actor_id,
        "Reserved stock for exchange",
        entity_type="inventory",
        entity_id=inventory.id,
        details=f"Reserved {qty} units; remaining available {inventory.available_quantity}",
    )
    return inventory


def _load_listing_and_inventory(exchange_request: ExchangeRequest):
    """Fetch paired Listing and Inventory rows for an exchange request, if still present."""
    listing = db.session.get(Listing, exchange_request.listing_id)
    if not listing:
        return None, None
    inventory = db.session.get(Inventory, listing.inventory_id)
    if not inventory:
        return listing, None
    return listing, inventory


def release_stock_reservation(
    exchange_request: ExchangeRequest,
    actor_id: int,
    reason: str = "cancelled",
) -> Inventory | None:
    """Release reserved stock back to available inventory and listing when cancelled or expired."""
    if not exchange_request.reserved_at:
        return None

    listing, inventory = _load_listing_and_inventory(exchange_request)
    if not inventory:
        return None

    release_qty = min(exchange_request.requested_quantity, inventory.reserved_quantity)
    if release_qty <= 0:
        exchange_request.reserved_at = None
        return inventory

    inventory.reserved_quantity -= release_qty
    inventory.available_quantity += release_qty
    listing.quantity += release_qty
    if listing.status == "sold_out" and listing.quantity > 0:
        listing.status = "active"

    exchange_request.reserved_at = None

    movement = InventoryMovement(
        inventory_id=inventory.id,
        actor_id=actor_id,
        movement_type="released",
        quantity_delta=release_qty,
        available_after=inventory.available_quantity,
        reserved_after=inventory.reserved_quantity,
        reference=exchange_request.reference_code,
        note=f"Released {release_qty} units ({reason})",
    )
    db.session.add(movement)
    log_activity(
        actor_id,
        f"Released reserved stock ({reason})",
        entity_type="inventory",
        entity_id=inventory.id,
        details=f"Returned {release_qty} units to available stock ({inventory.available_quantity} total available)",
    )
    return inventory


def finalize_reserved_stock(exchange_request: ExchangeRequest, actor_id: int) -> Inventory | None:
    """Move reserved stock to completed when physical handover/settlement succeeds."""
    listing, inventory = _load_listing_and_inventory(exchange_request)
    if not inventory:
        return None

    qty = min(exchange_request.requested_quantity, inventory.reserved_quantity)
    if qty > 0:
        inventory.reserved_quantity -= qty
        inventory.completed_quantity += qty

    exchange_request.reserved_at = None

    movement = InventoryMovement(
        inventory_id=inventory.id,
        actor_id=actor_id,
        movement_type="completed",
        quantity_delta=0,
        available_after=inventory.available_quantity,
        reserved_after=inventory.reserved_quantity,
        reference=exchange_request.reference_code,
        note=f"Completed exchange handover of {qty} units",
    )
    db.session.add(movement)
    return inventory


def release_expired_reservations(reference_time=None) -> int:
    """Find confirmed unfulfilled reservations past expires_at and release stock automatically."""
    ref = reference_time or utc_now()
    stale = ExchangeRequest.query.filter(
        ExchangeRequest.status == "confirmed",
        ExchangeRequest.reserved_at.isnot(None),
        ExchangeRequest.expires_at.isnot(None),
        ExchangeRequest.expires_at < ref,
    ).all()

    released_count = 0
    for req in stale:
        if req.transaction and req.transaction.status in ("in_transit", "completed"):
            continue
        release_stock_reservation(req, actor_id=req.seller_id, reason="expired")
        req.status = "expired"
        if req.transaction:
            req.transaction.status = "cancelled"
            req.transaction.cancelled_at = ref
            req.transaction.notes = "Reservation hold expired automatically."
        create_notification(
            user_id=req.buyer_id,
            title="Reservation Expired",
            message=f"Exchange {req.reference_code} expired before dispatch; stock returned to marketplace.",
            category="exchange",
            link_url=f"/exchanges/{req.id}",
        )
        create_notification(
            user_id=req.seller_id,
            title="Reservation Released",
            message=f"Expired hold on {req.reference_code} released {req.requested_quantity} units back to your listing.",
            category="inventory",
            link_url=f"/listings/{req.listing_id}",
        )
        released_count += 1

    if released_count:
        db.session.commit()
    return released_count
