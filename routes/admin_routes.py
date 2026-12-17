from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.business import Business
from models.exchange_request import ExchangeRequest
from models.listing import Listing, ListingReport
from models.transaction import Transaction
from models.user import User
from services.listing_service import resolve_listing_report
from services.stock_reservation import release_expired_reservations
from services.verification_service import verify_business
from utils.decorators import role_required
from utils.helpers import log_activity

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/users")
@login_required
@role_required("admin")
def users():
    role_filter = (request.args.get("role") or "").strip()
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)
    user_list = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=user_list, role_filter=role_filter)


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@login_required
@role_required("admin")
def toggle_user_active(user_id: int):
    target = db.get_or_404(User, user_id)
    if target.id == current_user.id:
        flash("You cannot deactivate your own active administrator account.", "warning")
        return redirect(url_for("admin.users"))
    target.is_active = not target.is_active
    log_activity(
        current_user.id,
        f"{'Activated' if target.is_active else 'Deactivated'} user",
        entity_type="user",
        entity_id=target.id,
        details=target.email,
    )
    db.session.commit()
    flash(f"Updated account status for {target.email}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/businesses")
@login_required
@role_required("admin")
def businesses():
    status_filter = (request.args.get("status") or "").strip()
    query = Business.query
    if status_filter:
        query = query.filter_by(verification_status=status_filter)
    business_list = query.order_by(Business.created_at.desc()).all()
    return render_template("admin/businesses.html", businesses=business_list, status_filter=status_filter)


@admin_bp.route("/verification")
@login_required
@role_required("admin")
def verification():
    pending = Business.query.filter_by(verification_status="pending").order_by(Business.created_at.asc()).all()
    reviewed = (
        Business.query.filter(Business.verification_status.in_(["verified", "rejected"]))
        .order_by(Business.updated_at.desc())
        .all()
    )
    return render_template("admin/verification.html", pending=pending, reviewed=reviewed)


@admin_bp.route("/businesses/<int:business_id>/verify", methods=["POST"])
@login_required
@role_required("admin")
def verify_business_view(business_id: int):
    business = db.get_or_404(Business, business_id)
    status = (request.form.get("status") or "verified").strip()
    notes = (request.form.get("notes") or "").strip()
    try:
        verify_business(business, current_user, status=status, notes=notes)
        flash(f"{business.business_name} marked as '{status}'.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    next_url = request.form.get("next") or url_for("admin.verification")
    return redirect(next_url)


@admin_bp.route("/listings")
@login_required
@role_required("admin")
def listings():
    filter_mode = (request.args.get("filter") or "").strip()
    query = Listing.query
    if filter_mode == "reported":
        query = query.filter_by(is_reported=True)
    elif filter_mode:
        query = query.filter_by(status=filter_mode)
    items = query.order_by(Listing.updated_at.desc()).all()
    open_reports = ListingReport.query.filter_by(status="open").order_by(ListingReport.created_at.desc()).all()
    return render_template(
        "admin/listings.html",
        listings=items,
        open_reports=open_reports,
        filter_mode=filter_mode,
    )


@admin_bp.route("/reports/<int:report_id>/resolve", methods=["POST"])
@login_required
@role_required("admin")
def resolve_report(report_id: int):
    report = db.get_or_404(ListingReport, report_id)
    action = (request.form.get("action") or "dismiss").strip()
    note = (request.form.get("resolution_note") or "").strip()
    resolve_listing_report(report, current_user.id, action=action, resolution_note=note)
    flash(f"Report #{report.id} resolved ({action}).", "success")
    return redirect(url_for("admin.listings", filter="reported"))


@admin_bp.route("/exchanges")
@login_required
@role_required("admin")
def exchange_monitor():
    requests_list = ExchangeRequest.query.order_by(ExchangeRequest.updated_at.desc()).all()
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    return render_template(
        "admin/exchange_monitor.html",
        requests=requests_list,
        transactions=transactions,
    )


@admin_bp.route("/exchanges/release-expired", methods=["POST"])
@login_required
@role_required("admin")
def trigger_release_expired():
    released = release_expired_reservations()
    flash(f"Checked reservation holds: {released} expired reservation(s) released.", "info")
    return redirect(url_for("admin.exchange_monitor"))
