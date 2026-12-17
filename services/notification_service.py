from extensions import db
from models.notification import Notification
from models.user import User


def create_notification(
    user_id: int,
    title: str,
    message: str,
    category: str = "exchange",
    link_url: str = None,
    commit: bool = False,
) -> Notification:
    """Create an in-app notification for a specific user."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link_url=link_url,
    )
    db.session.add(notif)
    if commit:
        db.session.commit()
    return notif


def notify_admins(
    title: str,
    message: str,
    category: str = "system",
    link_url: str = None,
    commit: bool = False,
) -> list:
    """Broadcast a notification to all active administrator accounts."""
    admins = User.query.filter_by(role="admin", is_active=True).all()
    created = []
    for admin in admins:
        created.append(
            create_notification(
                user_id=admin.id,
                title=title,
                message=message,
                category=category,
                link_url=link_url,
                commit=False,
            )
        )
    if commit:
        db.session.commit()
    return created


def mark_read(notification_id: int, user_id: int) -> bool:
    notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
    if not notif:
        return False
    notif.is_read = True
    db.session.commit()
    return True


def mark_all_read(user_id: int) -> int:
    count = Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return count
