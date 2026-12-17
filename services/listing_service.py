from extensions import db
from models import utc_now
from models.inventory import Inventory
from models.listing import Listing, ListingReport
from models.product import Product
from services.notification_service import create_notification, notify_admins
from utils.helpers import generate_code, log_activity


def create_listing(
    inventory: Inventory,
    actor_id: int,
    quantity: int,
    expected_price: float,
    condition: str,
    location: str = None,
    min_order_quantity: int = 1,
    original_price: float = None,
    expiry_date=None,
    notes: str = None,
) -> Listing:
    """Publish a marketplace surplus listing backed by an inventory batch."""
    if quantity <= 0:
        raise ValueError("Listing quantity must be greater than zero.")
    if quantity > inventory.available_quantity:
        raise ValueError(
            f"Listing quantity ({quantity}) exceeds available inventory ({inventory.available_quantity})."
        )
    if quantity > inventory.unlisted_available_quantity:
        raise ValueError(
            f"Only {inventory.unlisted_available_quantity} unlisted units remain available in this batch."
        )
    if expected_price <= 0:
        raise ValueError("Expected price must be greater than zero.")
    if min_order_quantity < 1 or min_order_quantity > quantity:
        raise ValueError("Minimum order quantity must be between 1 and the listed quantity.")

    listing = Listing(
        listing_code=generate_code("LST", 6),
        inventory_id=inventory.id,
        quantity=quantity,
        initial_quantity=quantity,
        min_order_quantity=min_order_quantity,
        expected_price=expected_price,
        original_price=original_price if original_price else inventory.product.reference_mrp,
        condition=condition,
        location=(location or inventory.warehouse_location or inventory.business.location).strip(),
        expiry_date=expiry_date,
        notes=notes,
        status="active",
    )
    db.session.add(listing)
    db.session.flush()

    log_activity(
        actor_id,
        "Published surplus listing",
        entity_type="listing",
        entity_id=listing.id,
        details=f"{listing.listing_code} · {inventory.product.product_name} ({quantity} {inventory.product.unit} @ ₹{expected_price})",
    )
    db.session.commit()
    return listing


def update_listing(
    listing: Listing,
    actor_id: int,
    quantity: int,
    expected_price: float,
    condition: str,
    location: str,
    min_order_quantity: int = 1,
    original_price: float = None,
    expiry_date=None,
    notes: str = None,
    status: str = None,
) -> Listing:
    """Update listing terms while keeping listed quantity aligned with inventory."""
    if quantity < 0:
        raise ValueError("Listing quantity cannot be negative.")
    other_listed = sum(
        lst.quantity
        for lst in listing.inventory.listings
        if lst.id != listing.id and lst.status in ("active", "paused")
    )
    max_allowed = max(0, listing.inventory.available_quantity - other_listed)
    if quantity > max_allowed:
        raise ValueError(
            f"Requested quantity ({quantity}) exceeds unallocated available inventory ({max_allowed})."
        )
    if expected_price <= 0:
        raise ValueError("Expected price must be greater than zero.")
    if quantity > 0 and (min_order_quantity < 1 or min_order_quantity > quantity):
        raise ValueError("Minimum order quantity must be between 1 and listing quantity.")

    listing.quantity = quantity
    listing.expected_price = expected_price
    listing.condition = condition
    listing.location = location.strip()
    listing.min_order_quantity = min_order_quantity
    listing.original_price = original_price
    listing.expiry_date = expiry_date
    listing.notes = notes
    if status in ("active", "paused", "closed"):
        listing.status = "sold_out" if (quantity == 0 and status == "active") else status
    elif quantity == 0:
        listing.status = "sold_out"

    log_activity(
        actor_id,
        "Updated listing",
        entity_type="listing",
        entity_id=listing.id,
        details=f"{listing.listing_code} qty={quantity}, price=₹{expected_price}, status={listing.status}",
    )
    db.session.commit()
    return listing


def report_listing(listing: Listing, reporter_id: int, reason: str, details: str = None) -> ListingReport:
    """Allow buyers/users to flag misleading or problematic listings for admin review."""
    report = ListingReport(
        listing_id=listing.id,
        reporter_id=reporter_id,
        reason=reason.strip(),
        details=details.strip() if details else None,
        status="open",
    )
    listing.is_reported = True
    listing.report_count += 1
    db.session.add(report)
    db.session.flush()

    notify_admins(
        title="Listing Reported for Review",
        message=f"Listing {listing.listing_code} ({listing.product.product_name}) was reported: {reason}.",
        category="report",
        link_url="/admin/listings?filter=reported",
    )
    log_activity(
        reporter_id,
        "Reported listing",
        entity_type="listing",
        entity_id=listing.id,
        details=f"Reason: {reason}",
    )
    db.session.commit()
    return report


def resolve_listing_report(
    report: ListingReport,
    admin_id: int,
    action: str,
    resolution_note: str = None,
) -> ListingReport:
    """Admin action to dismiss a listing report or suspend the offending listing."""
    listing = report.listing
    now = utc_now()

    if action == "suspend":
        listing.status = "suspended"
        for open_rep in listing.reports:
            if open_rep.status == "open":
                open_rep.status = "action_taken"
                open_rep.reviewed_by = admin_id
                open_rep.resolution_note = resolution_note or "Listing suspended by administrator."
                open_rep.resolved_at = now
        create_notification(
            user_id=listing.business.owner_id,
            title="Listing Suspended",
            message=f"Your listing {listing.listing_code} ({listing.product.product_name}) was suspended after moderation review.",
            category="report",
            link_url=f"/listings/{listing.id}",
        )
    else:
        for open_rep in listing.reports:
            if open_rep.status == "open":
                open_rep.status = "dismissed"
                open_rep.reviewed_by = admin_id
                open_rep.resolution_note = resolution_note or "Report reviewed and dismissed."
                open_rep.resolved_at = now
        listing.is_reported = False

    log_activity(
        admin_id,
        f"Resolved listing report ({action})",
        entity_type="listing",
        entity_id=listing.id,
        details=resolution_note or action,
    )
    db.session.commit()
    return report



def filter_active_listings(
    q: str = "",
    category_id: int | None = None,
    location: str = "",
    condition: str = "",
    min_qty: int | None = None,
    max_price: float | None = None,
    sort_by: str = "newest",
    include_location_in_q: bool = True,
):
    """Query active marketplace listings with uniform text, category, and bound filters."""
    query = (
        Listing.query.join(Inventory)
        .join(Product)
        .filter(Listing.status == "active", Listing.quantity > 0)
    )
    if q:
        like_term = f"%{q}%"
        clauses = [
            Product.product_name.ilike(like_term),
            Product.description.ilike(like_term),
            Product.sku.ilike(like_term),
        ]
        if include_location_in_q:
            clauses.append(Listing.location.ilike(like_term))
        query = query.filter(db.or_(*clauses))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if location:
        query = query.filter(Listing.location.ilike(f"%{location}%"))
    if condition:
        query = query.filter(Listing.condition == condition)
    if min_qty:
        query = query.filter(Listing.quantity >= min_qty)
    if max_price:
        query = query.filter(Listing.expected_price <= max_price)

    order_map = {
        "price_asc": Listing.expected_price.asc(),
        "price_desc": Listing.expected_price.desc(),
        "quantity_desc": Listing.quantity.desc(),
    }
    return query.order_by(order_map.get(sort_by, Listing.created_at.desc())).all()



def compute_discount_percent(expected_price: float, original_price: float | None) -> float:
    """Calculate discount percentage vs reference MRP safely."""
    if not original_price or original_price <= 0 or expected_price >= original_price:
        return 0.0
    return round(((original_price - expected_price) / original_price) * 100.0, 1)



def compute_listing_liquidity(listing) -> dict:
    """Summarize remaining available ratio and valuation metrics for an active lot."""
    init_qty = max(1, int(getattr(listing, "initial_quantity", 0) or getattr(listing, "quantity", 0) or 1))
    rem_qty = max(0, int(getattr(listing, "quantity", 0) or 0))
    remaining_ratio = round((rem_qty / init_qty) * 100.0, 2)
    return {
        "listing_id": getattr(listing, "id", None),
        "remaining_quantity": rem_qty,
        "initial_quantity": init_qty,
        "remaining_percent": min(100.0, remaining_ratio),
        "lot_value": round(rem_qty * float(getattr(listing, "expected_price", 0) or 0), 2),
    }



def is_bulk_ready_listing(listing, min_lot_value: float = 1000.0) -> bool:
    """Return True when active lot valuation meets wholesale bulk threshold."""
    metrics = compute_listing_liquidity(listing)
    return getattr(listing, "status", "") == "active" and metrics["lot_value"] >= float(min_lot_value)
