from extensions import db
from models import utc_now


class Listing(db.Model):
    """Public surplus stock listing published from an inventory batch."""

    __tablename__ = "listings"

    id = db.Column(db.Integer, primary_key=True)
    listing_code = db.Column(db.String(40), unique=True, nullable=True, index=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey("inventory.id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    initial_quantity = db.Column(db.Integer, nullable=False, default=0)
    min_order_quantity = db.Column(db.Integer, nullable=False, default=1)
    expected_price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float, nullable=True)
    condition = db.Column(db.String(60), nullable=False, default="New - Overstock", index=True)
    location = db.Column(db.String(120), nullable=False, index=True)
    expiry_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    is_reported = db.Column(db.Boolean, nullable=False, default=False, index=True)
    report_count = db.Column(db.Integer, nullable=False, default=0)
    views_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    inventory = db.relationship("Inventory", back_populates="listings")
    exchange_requests = db.relationship(
        "ExchangeRequest",
        back_populates="listing",
        cascade="all, delete-orphan",
    )
    reports = db.relationship(
        "ListingReport",
        back_populates="listing",
        cascade="all, delete-orphan",
        order_by="ListingReport.created_at.desc()",
    )

    @property
    def product(self):
        return self.inventory.product if self.inventory else None

    @property
    def business(self):
        return self.inventory.business if self.inventory else None

    @property
    def anchor_price(self):
        if self.original_price and self.original_price > 0:
            return self.original_price
        if self.product and self.product.reference_mrp:
            return self.product.reference_mrp
        return None

    @property
    def discount_percent(self) -> int:
        anchor = self.anchor_price
        if not anchor or anchor <= self.expected_price:
            return 0
        return round(((anchor - self.expected_price) / anchor) * 100)

    @property
    def total_lot_value(self) -> float:
        return round(self.quantity * self.expected_price, 2)

    def __repr__(self) -> str:
        return f"<Listing #{self.id} qty={self.quantity} ₹{self.expected_price}>"


class ListingReport(db.Model):
    """Buyer or user report flagging an inaccurate or suspicious listing for admin review."""

    __tablename__ = "listing_reports"

    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False, index=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    reason = db.Column(db.String(120), nullable=False)
    details = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    resolution_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    resolved_at = db.Column(db.DateTime, nullable=True)

    listing = db.relationship("Listing", back_populates="reports")
    reporter = db.relationship("User", foreign_keys=[reporter_id])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])

    def __repr__(self) -> str:
        return f"<ListingReport #{self.id} listing={self.listing_id} ({self.status})>"
