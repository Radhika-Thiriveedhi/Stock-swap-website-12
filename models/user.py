from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager
from models import utc_now


class User(UserMixin, db.Model):
    """Platform account representing a Seller, Buyer, or Administrator."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="buyer", index=True)
    phone = db.Column(db.String(30), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    reset_token = db.Column(db.String(120), nullable=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    last_login_at = db.Column(db.DateTime, nullable=True)

    business = db.relationship(
        "Business",
        back_populates="owner",
        foreign_keys="Business.owner_id",
        uselist=False,
        cascade="all, delete-orphan",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Notification.created_at.desc()",
    )
    activity_logs = db.relationship(
        "ActivityLog",
        back_populates="user",
        order_by="ActivityLog.created_at.desc()",
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_seller(self) -> bool:
        return self.role == "seller"

    @property
    def is_buyer(self) -> bool:
        return self.role == "buyer"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def has_verified_business(self) -> bool:
        return bool(self.business and self.business.verification_status == "verified")

    @property
    def unread_notifications_count(self) -> int:
        return sum(1 for n in self.notifications if not n.is_read)

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    """Load active user by primary key for Flask-Login sessions."""
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
