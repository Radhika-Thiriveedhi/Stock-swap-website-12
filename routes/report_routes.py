from flask import Blueprint, jsonify, render_template, send_file
from flask_login import current_user, login_required

from models.exchange_request import ExchangeRequest
from models.inventory import Inventory
from models.transaction import Transaction
from models.listing import Listing
from services.report_service import (
    export_report_csv,
    get_buyer_report_data,
    get_platform_overview_metrics,
    get_seller_report_data,
    summarize_marketplace_liquidity,
)

report_bp = Blueprint("report", __name__, url_prefix="/reports")


@report_bp.route("/")
@login_required
def reports_home():
    platform_metrics = get_platform_overview_metrics()
    seller_data = (
        get_seller_report_data(current_user.business.id)
        if current_user.is_seller and current_user.business
        else None
    )
    buyer_data = get_buyer_report_data(current_user.id) if current_user.is_buyer else None
    return render_template(
        "reports/reports.html",
        platform_metrics=platform_metrics,
        seller_data=seller_data,
        buyer_data=buyer_data,
    )


@report_bp.route("/inventory")
@login_required
def inventory_report():
    if current_user.is_seller and current_user.business:
        items = Inventory.query.filter_by(business_id=current_user.business.id).all()
    else:
        items = Inventory.query.all()
    return render_template("reports/inventory_report.html", items=items)


@report_bp.route("/exchanges")
@login_required
def exchange_report():
    if current_user.is_seller:
        requests_list = ExchangeRequest.query.filter_by(seller_id=current_user.id).order_by(ExchangeRequest.created_at.desc()).all()
    elif current_user.is_buyer:
        requests_list = ExchangeRequest.query.filter_by(buyer_id=current_user.id).order_by(ExchangeRequest.created_at.desc()).all()
    else:
        requests_list = ExchangeRequest.query.order_by(ExchangeRequest.created_at.desc()).all()
    platform_metrics = get_platform_overview_metrics()
    return render_template("reports/exchange_report.html", requests=requests_list, metrics=platform_metrics)


@report_bp.route("/sales")
@login_required
def sales_report():
    if current_user.is_seller:
        txns = Transaction.query.filter_by(seller_id=current_user.id).order_by(Transaction.created_at.desc()).all()
    elif current_user.is_buyer:
        txns = Transaction.query.filter_by(buyer_id=current_user.id).order_by(Transaction.created_at.desc()).all()
    else:
        txns = Transaction.query.order_by(Transaction.created_at.desc()).all()

    confirmed_txns = [t for t in txns if t.status in ("confirmed", "in_transit", "completed")]
    total_volume = round(sum(t.total_amount for t in confirmed_txns), 2)
    total_units = sum(t.final_quantity for t in confirmed_txns)
    return render_template(
        "reports/sales_report.html",
        transactions=txns,
        total_volume=total_volume,
        total_units=total_units,
    )


@report_bp.route("/export/<string:report_type>")
@login_required
def export_csv(report_type: str):
    if report_type not in ("inventory", "transactions"):
        report_type = "transactions"
    filepath = export_report_csv(report_type, current_user)
    return send_file(filepath, as_attachment=True)



@report_bp.route("/api/liquidity-summary")
@login_required
def api_liquidity_summary():
    """Return marketplace-wide active lot liquidity totals over JSON."""
    lots = Listing.query.filter_by(status="active").all()
    data = summarize_marketplace_liquidity(lots)
    data["requested_by_role"] = current_user.role
    return jsonify(data)
