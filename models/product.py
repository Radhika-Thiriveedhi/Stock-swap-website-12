from extensions import db
from models import utc_now


class Product(db.Model):
    """Catalog item owned by a seller business."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False, index=True)
    product_name = db.Column(db.String(160), nullable=False, index=True)
    sku = db.Column(db.String(60), nullable=True, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    unit = db.Column(db.String(30), nullable=False, default="units")
    reference_mrp = db.Column(db.Float, nullable=True)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    business = db.relationship("Business", back_populates="products")
    category = db.relationship("Category", back_populates="products")
    inventory_items = db.relationship(
        "Inventory",
        back_populates="product",
        cascade="all, delete-orphan",
    )

    @property
    def total_available_stock(self) -> int:
        return sum(item.available_quantity for item in self.inventory_items)

    def __repr__(self) -> str:
        return f"<Product {self.product_name} ({self.unit})>"
