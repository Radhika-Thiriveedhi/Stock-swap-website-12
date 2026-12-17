from extensions import db
from models import utc_now


class Inventory(db.Model):
    """Warehouse stock batch tracking total, available, reserved, and completed quantities."""

    __tablename__ = "inventory"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    batch_code = db.Column(db.String(60), nullable=True)
    warehouse_location = db.Column(db.String(140), nullable=True)
    total_quantity = db.Column(db.Integer, nullable=False, default=0)
    available_quantity = db.Column(db.Integer, nullable=False, default=0)
    reserved_quantity = db.Column(db.Integer, nullable=False, default=0)
    completed_quantity = db.Column(db.Integer, nullable=False, default=0)
    unit_cost = db.Column(db.Float, nullable=True)
    reorder_note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    business = db.relationship("Business", back_populates="inventory_items")
    product = db.relationship("Product", back_populates="inventory_items")
    listings = db.relationship(
        "Listing",
        back_populates="inventory",
        cascade="all, delete-orphan",
    )
    movements = db.relationship(
        "InventoryMovement",
        back_populates="inventory",
        cascade="all, delete-orphan",
        order_by="InventoryMovement.created_at.desc()",
    )

    @property
    def active_listed_quantity(self) -> int:
        return sum(
            lst.quantity
            for lst in self.listings
            if lst.status in ("active", "paused")
        )

    @property
    def unlisted_available_quantity(self) -> int:
        return max(0, self.available_quantity - self.active_listed_quantity)

    @property
    def utilization_percent(self) -> float:
        if self.total_quantity <= 0:
            return 0.0
        committed = self.reserved_quantity + self.completed_quantity
        return round((committed / self.total_quantity) * 100, 1)

    def __repr__(self) -> str:
        return f"<Inventory #{self.id} avail={self.available_quantity} res={self.reserved_quantity}>"


class InventoryMovement(db.Model):
    """Immutable audit trail for every stock addition, reservation, release, or completion."""

    __tablename__ = "inventory_movements"

    id = db.Column(db.Integer, primary_key=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey("inventory.id"), nullable=False, index=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    movement_type = db.Column(db.String(30), nullable=False)
    quantity_delta = db.Column(db.Integer, nullable=False)
    available_after = db.Column(db.Integer, nullable=False)
    reserved_after = db.Column(db.Integer, nullable=False)
    reference = db.Column(db.String(80), nullable=True)
    note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    inventory = db.relationship("Inventory", back_populates="movements")
    actor = db.relationship("User")

    def __repr__(self) -> str:
        return f"<InventoryMovement {self.movement_type} {self.quantity_delta:+d}>"
