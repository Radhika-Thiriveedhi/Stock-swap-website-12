from extensions import db
from models import utc_now


class Negotiation(db.Model):
    """Individual price proposal or counter-offer inside an exchange request thread."""

    __tablename__ = "negotiations"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("exchange_requests.id"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    offered_price = db.Column(db.Float, nullable=False)
    proposed_quantity = db.Column(db.Integer, nullable=True)
    message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    responded_at = db.Column(db.DateTime, nullable=True)

    exchange_request = db.relationship("ExchangeRequest", back_populates="negotiations")
    sender = db.relationship("User", foreign_keys=[sender_id])

    def __repr__(self) -> str:
        return f"<Negotiation #{self.id} ₹{self.offered_price} ({self.status})>"
