from extensions import db
from models import utc_now


class Notification(db.Model):
    """In-app notification informing buyers, sellers, and admins of trade updates."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(140), nullable=False, default="Trade Update")
    message = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(30), nullable=False, default="exchange")
    link_url = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification #{self.id} user={self.user_id} read={self.is_read}>"
