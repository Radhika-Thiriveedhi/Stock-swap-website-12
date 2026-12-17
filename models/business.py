from extensions import db
from models import utc_now


class Business(db.Model):
    """Registered B2B organization profile owned by a Seller or Buyer."""

    __tablename__ = "businesses"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    business_name = db.Column(db.String(160), nullable=False, index=True)
    business_type = db.Column(db.String(60), nullable=False, default="Wholesaler")
    location = db.Column(db.String(120), nullable=False, index=True)
    address = db.Column(db.String(255), nullable=True)
    pincode = db.Column(db.String(20), nullable=True)
    gst_number = db.Column(db.String(30), nullable=True)
    contact_email = db.Column(db.String(150), nullable=True)
    contact_phone = db.Column(db.String(30), nullable=True)
    description = db.Column(db.Text, nullable=True)
    verification_status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    verification_notes = db.Column(db.Text, nullable=True)
    verified_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    verified_at = db.Column(db.DateTime, nullable=True)
    document_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    owner = db.relationship("User", back_populates="business", foreign_keys=[owner_id])
    verifier = db.relationship("User", foreign_keys=[verified_by])
    products = db.relationship(
        "Product",
        back_populates="business",
        cascade="all, delete-orphan",
    )
    inventory_items = db.relationship(
        "Inventory",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "verified"

    @property
    def city(self) -> str:
        return self.location.split(",")[0].strip() if self.location else ""

    def __repr__(self) -> str:
        return f"<Business {self.business_name} ({self.verification_status})>"
