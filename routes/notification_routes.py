from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from models.notification import Notification
from services.notification_service import mark_all_read, mark_read
from utils.validators import is_safe_redirect_url

notification_bp = Blueprint("notification", __name__, url_prefix="/notifications")


@notification_bp.route("/")
@login_required
def notifications_list():
    filter_mode = request.args.get("filter") or "all"
    query = Notification.query.filter_by(user_id=current_user.id)
    if filter_mode == "unread":
        query = query.filter_by(is_read=False)
    items = query.order_by(Notification.created_at.desc()).all()
    return render_template(
        "notifications/notifications.html",
        notifications=items,
        filter_mode=filter_mode,
    )


@notification_bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notification_id: int):
    ok = mark_read(notification_id, current_user.id)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": ok})
    candidate = request.form.get("next")
    target = candidate if is_safe_redirect_url(candidate) else url_for("notification.notifications_list")
    return redirect(target)


@notification_bp.route("/mark-all-read", methods=["POST"])
@login_required
def mark_all():
    count = mark_all_read(current_user.id)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"marked": count})
    return redirect(url_for("notification.notifications_list"))



@notification_bp.route("/api/summary")
@login_required
def api_notifications_summary():
    """Return unread and total notification counts for the active user."""
    total = Notification.query.filter_by(user_id=current_user.id).count()
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({"total": total, "unread": unread})
