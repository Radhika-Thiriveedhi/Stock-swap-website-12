from extensions import db
from models import utc_now


class ExchangeRequest(db.Model):
    """Buyer request to purchase a specific surplus quantity from a listing."""

    __tablename__ = "exchange_requests"

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(40), unique=True, nullable=True, index=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    buyer_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    seller_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True)
    requested_quantity = db.Column(db.Integer, nullable=False)
    offered_price = db.Column(db.Float, nullable=False)
    agreed_price = db.Column(db.Float, nullable=True)
    message = db.Column(db.Text, nullable=True)
    delivery_preference = db.Column(db.String(60), nullable=False, default="Buyer Pickup")
    expected_by_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(25), nullable=False, default="pending", index=True)
    reserved_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    listing = db.relationship("Listing", back_populates="exchange_requests")
    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])
    buyer_business = db.relationship("Business", foreign_keys=[buyer_business_id])
    seller_business = db.relationship("Business", foreign_keys=[seller_business_id])
    negotiations = db.relationship(
        "Negotiation",
        back_populates="exchange_request",
        cascade="all, delete-orphan",
        order_by="Negotiation.created_at.asc()",
    )
    transaction = db.relationship(
        "Transaction",
        back_populates="exchange_request",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @property
    def effective_price(self) -> float:
        return self.agreed_price if self.agreed_price is not None else self.offered_price

    @property
    def total_value(self) -> float:
        return round(self.requested_quantity * self.effective_price, 2)

    @property
    def latest_offer(self):
        return self.negotiations[-1] if self.negotiations else None

    @property
    def is_open(self) -> bool:
        return self.status in ("pending", "negotiating")

    def __repr__(self) -> str:
        return f"<ExchangeRequest #{self.id} qty={self.requested_quantity} ({self.status})>"
