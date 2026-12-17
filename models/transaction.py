from extensions import db
from models import utc_now


class Transaction(db.Model):
    """Confirmed or completed B2B stock exchange settlement record."""

    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    transaction_code = db.Column(db.String(40), unique=True, nullable=True, index=True)
    request_id = db.Column(db.Integer, db.ForeignKey("exchange_requests.id"), unique=True, nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    seller_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True)
    buyer_business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False)
    final_quantity = db.Column(db.Integer, nullable=False)
    final_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(25), nullable=False, default="confirmed", index=True)
    document_path = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    confirmed_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    completed_at = db.Column(db.DateTime, nullable=True)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    exchange_request = db.relationship("ExchangeRequest", back_populates="transaction")
    seller = db.relationship("User", foreign_keys=[seller_id])
    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller_business = db.relationship("Business", foreign_keys=[seller_business_id])
    buyer_business = db.relationship("Business", foreign_keys=[buyer_business_id])
    listing = db.relationship("Listing")

    def __repr__(self) -> str:
        return f"<Transaction {self.transaction_code} ₹{self.total_amount} ({self.status})>"
