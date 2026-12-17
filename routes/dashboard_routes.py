import os

from flask import Blueprint, abort, current_app, make_response, redirect, render_template, send_from_directory, url_for
from flask_login import current_user, login_required

from extensions import db
from models.activity_log import ActivityLog
from models.listing import Listing, ListingReport
from models.transaction import Transaction
from models.business import Business
from models.category import Category
from models.exchange_request import ExchangeRequest
from models.inventory import Inventory
from services.inventory_service import get_business_inventory_summary
from services.report_service import get_buyer_report_data, get_platform_overview_metrics, get_seller_report_data
from utils.decorators import role_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    featured_listings = (
        Listing.query.filter_by(status="active")
        .filter(Listing.quantity > 0)
        .order_by(Listing.created_at.desc())
        .limit(6)
        .all()
    )
    categories = Category.query.order_by(Category.category_name.asc()).all()
    metrics = get_platform_overview_metrics()
    return render_template(
        "index.html",
        featured_listings=featured_listings,
        categories=categories,
        metrics=metrics,
    )


@dashboard_bp.route("/dashboard")
@login_required
def home_dashboard():
    if current_user.is_admin:
        return redirect(url_for("dashboard.admin_dashboard"))
    if current_user.is_seller:
        return redirect(url_for("dashboard.seller_dashboard"))
    return redirect(url_for("dashboard.buyer_dashboard"))


@dashboard_bp.route("/dashboard/seller")
@login_required
@role_required("seller", "admin")
def seller_dashboard():
    business = current_user.business
    if not business and current_user.is_seller:
        return redirect(url_for("business.edit_business"))

    if business:
        summary = get_business_inventory_summary(business.id)
        report_data = get_seller_report_data(business.id)
        active_listings = (
            Listing.query.join(Inventory)
            .filter(Inventory.business_id == business.id, Listing.status == "active")
            .order_by(Listing.created_at.desc())
            .all()
        )
    else:
        summary = {"batch_count": 0, "total_units": 0, "available_units": 0, "reserved_units": 0, "completed_units": 0}
        report_data = {"revenue": 0, "listed_value": 0, "category_labels": [], "category_values": []}
        active_listings = []

    incoming_requests = (
        ExchangeRequest.query.filter_by(seller_id=current_user.id)
        .order_by(ExchangeRequest.updated_at.desc())
        .limit(8)
        .all()
    )
    open_incoming_count = ExchangeRequest.query.filter(
        ExchangeRequest.seller_id == current_user.id,
        ExchangeRequest.status.in_(["pending", "negotiating"]),
    ).count()

    recent_transactions = (
        Transaction.query.filter_by(seller_id=current_user.id)
        .order_by(Transaction.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard/seller_dashboard.html",
        business=business,
        summary=summary,
        report_data=report_data,
        active_listings=active_listings,
        incoming_requests=incoming_requests,
        open_incoming_count=open_incoming_count,
        recent_transactions=recent_transactions,
    )


@dashboard_bp.route("/dashboard/buyer")
@login_required
@role_required("buyer", "admin")
def buyer_dashboard():
    business = current_user.business
    report_data = get_buyer_report_data(current_user.id)
    outgoing_requests = (
        ExchangeRequest.query.filter_by(buyer_id=current_user.id)
        .order_by(ExchangeRequest.updated_at.desc())
        .limit(8)
        .all()
    )
    open_requests_count = ExchangeRequest.query.filter(
        ExchangeRequest.buyer_id == current_user.id,
        ExchangeRequest.status.in_(["pending", "negotiating"]),
    ).count()
    confirmed_deals_count = Transaction.query.filter(
        Transaction.buyer_id == current_user.id,
        Transaction.status.in_(["confirmed", "in_transit", "completed"]),
    ).count()

    recommended_listings = (
        Listing.query.filter_by(status="active")
        .filter(Listing.quantity > 0)
        .order_by(Listing.created_at.desc())
        .limit(6)
        .all()
    )
    categories = Category.query.order_by(Category.category_name.asc()).all()

    return render_template(
        "dashboard/buyer_dashboard.html",
        business=business,
        report_data=report_data,
        outgoing_requests=outgoing_requests,
        open_requests_count=open_requests_count,
        confirmed_deals_count=confirmed_deals_count,
        recommended_listings=recommended_listings,
        categories=categories,
    )


@dashboard_bp.route("/dashboard/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    metrics = get_platform_overview_metrics()
    pending_businesses = (
        Business.query.filter_by(verification_status="pending")
        .order_by(Business.created_at.desc())
        .limit(6)
        .all()
    )
    open_reports = (
        ListingReport.query.filter_by(status="open")
        .order_by(ListingReport.created_at.desc())
        .limit(6)
        .all()
    )
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(10).all()

    return render_template(
        "dashboard/admin_dashboard.html",
        metrics=metrics,
        pending_businesses=pending_businesses,
        open_reports=open_reports,
        recent_logs=recent_logs,
    )


@dashboard_bp.route("/dashboard/overview")
@login_required
def overview():
    metrics = get_platform_overview_metrics()
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(8).all()
    return render_template(
        "dashboard/overview.html",
        metrics=metrics,
        recent_transactions=recent_transactions,
    )


@dashboard_bp.route("/uploads/<string:folder>/<path:filename>")
def serve_upload(folder: str, filename: str):
    """Serve uploaded assets safely from configured upload folders."""
    folder_map = {
        "product_images": current_app.config["PRODUCT_IMAGE_FOLDER"],
        "business_documents": current_app.config["BUSINESS_DOC_FOLDER"],
        "exchange_documents": current_app.config["EXCHANGE_DOC_FOLDER"],
    }
    target_dir = folder_map.get(folder)
    if not target_dir:
        abort(404)

    if folder in ("business_documents", "exchange_documents") and not current_user.is_authenticated:
        abort(403)

    safe_name = os.path.basename(filename)
    resp = make_response(send_from_directory(target_dir, safe_name))
    resp.headers["X-Content-Type-Options"] = "nosniff"
    if folder in ("business_documents", "exchange_documents"):
        resp.headers["Content-Security-Policy"] = "sandbox"
        resp.headers["Content-Disposition"] = f'attachment; filename="{safe_name}"'
    return resp


@dashboard_bp.route("/health")
def health_check():
    db.session.execute(db.text("SELECT 1"))
    return {"status": "ok", "app": "StockSwap"}, 200



@dashboard_bp.route("/api/workspace/summary")
@login_required
def api_workspace_summary():
    """Return high-level marketplace metrics and verification tallies over JSON."""
    metrics = get_platform_overview_metrics()
    return {
        "user_role": current_user.role,
        "active_listings": metrics["active_listings"],
        "verified_businesses": metrics["verified_businesses"],
        "pending_verifications": metrics["pending_verifications"],
        "total_requests": metrics["total_requests"],
        "gmv": metrics["gmv"],
    }, 200
