from extensions import db
from models.inventory import Inventory, InventoryMovement
from models.product import Product
from utils.helpers import generate_code, log_activity


def create_inventory_batch(
    business_id: int,
    product: Product,
    total_quantity: int,
    actor_id: int,
    batch_code: str = None,
    warehouse_location: str = None,
    unit_cost: float = None,
    reorder_note: str = None,
) -> Inventory:
    """Register a new surplus inventory batch and log its opening stock movement."""
    if total_quantity <= 0:
        raise ValueError("Initial batch quantity must be greater than zero.")
    if product.business_id != business_id:
        raise ValueError("Product does not belong to this business.")

    item = Inventory(
        business_id=business_id,
        product_id=product.id,
        batch_code=batch_code.strip() if batch_code else generate_code("LOT", 5),
        warehouse_location=warehouse_location.strip() if warehouse_location else product.business.location,
        total_quantity=total_quantity,
        available_quantity=total_quantity,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=unit_cost,
        reorder_note=reorder_note,
    )
    db.session.add(item)
    db.session.flush()

    movement = InventoryMovement(
        inventory_id=item.id,
        actor_id=actor_id,
        movement_type="initial",
        quantity_delta=total_quantity,
        available_after=item.available_quantity,
        reserved_after=item.reserved_quantity,
        reference=item.batch_code,
        note=f"Opening stock registered for {product.product_name}",
    )
    db.session.add(movement)
    log_activity(
        actor_id,
        "Added inventory batch",
        entity_type="inventory",
        entity_id=item.id,
        details=f"{product.product_name}: +{total_quantity} {product.unit} (Batch {item.batch_code})",
    )
    db.session.commit()
    return item


def adjust_inventory(
    inventory: Inventory,
    delta: int,
    actor_id: int,
    movement_type: str = "adjustment",
    note: str = None,
) -> Inventory:
    """Safely increment or decrement available stock while respecting reserved quantities."""
    new_available = inventory.available_quantity + delta
    if new_available < 0:
        raise ValueError(
            f"Cannot reduce available stock below 0 (current available: {inventory.available_quantity})."
        )
    new_total = inventory.total_quantity + delta
    if new_total < inventory.reserved_quantity + inventory.completed_quantity:
        raise ValueError("Total quantity cannot be less than reserved plus completed units.")

    inventory.available_quantity = new_available
    inventory.total_quantity = new_total

    # Cap any active listing quantities that exceed newly reduced available stock
    if delta < 0:
        for listing in inventory.listings:
            if listing.status in ("active", "paused") and listing.quantity > new_available:
                listing.quantity = new_available
                if listing.quantity == 0:
                    listing.status = "sold_out"

    movement = InventoryMovement(
        inventory_id=inventory.id,
        actor_id=actor_id,
        movement_type=movement_type,
        quantity_delta=delta,
        available_after=inventory.available_quantity,
        reserved_after=inventory.reserved_quantity,
        reference=inventory.batch_code,
        note=note or f"Manual stock {movement_type}",
    )
    db.session.add(movement)
    log_activity(
        actor_id,
        "Adjusted inventory quantity",
        entity_type="inventory",
        entity_id=inventory.id,
        details=f"Delta {delta:+d}; available now {inventory.available_quantity}",
    )
    db.session.commit()
    return inventory


def summarize_inventory_items(items: list) -> dict:
    """Aggregate stock quantities across any pre-queried list of Inventory rows."""
    return {
        "batch_count": len(items),
        "total_units": sum(i.total_quantity for i in items),
        "available_units": sum(i.available_quantity for i in items),
        "reserved_units": sum(i.reserved_quantity for i in items),
        "completed_units": sum(i.completed_quantity for i in items),
    }


def get_business_inventory_summary(business_id: int) -> dict:
    """Aggregate stock quantities across all inventory batches for a seller."""
    items = Inventory.query.filter_by(business_id=business_id).all()
    return summarize_inventory_items(items)
