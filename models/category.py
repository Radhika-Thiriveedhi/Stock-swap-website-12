from extensions import db
from models import utc_now


class Category(db.Model):
    """Product classification taxonomy for surplus inventory."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(110), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255), nullable=True)
    icon_name = db.Column(db.String(60), nullable=False, default="bi-box-seam")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    products = db.relationship("Product", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.category_name}>"
