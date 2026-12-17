from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.exchange_request import ExchangeRequest
from models.listing import Listing
from services.exchange_service import (
    accept_request_directly,
    cancel_request,
    create_exchange_request,
    reject_request,
)
from utils.decorators import role_required
from utils.helpers import redirect_transaction_or
from utils.validators import parse_optional_date, parse_positive_float, parse_positive_int

exchange_bp = Blueprint("exchange", __name__, url_prefix="/exchanges")


@exchange_bp.route("/")
@login_required
def exchange_requests():
    if current_user.is_admin:
        requests_list = ExchangeRequest.query.order_by(ExchangeRequest.updated_at.desc()).all()
    elif current_user.is_seller:
        requests_list = (
            ExchangeRequest.query.filter_by(seller_id=current_user.id)
            .order_by(ExchangeRequest.updated_at.desc())
            .all()
        )
    else:
        requests_list = (
            ExchangeRequest.query.filter_by(buyer_id=current_user.id)
            .order_by(ExchangeRequest.updated_at.desc())
            .all()
        )
    return render_template("exchanges/exchange_requests.html", requests=requests_list)


@exchange_bp.route("/incoming")
@login_required
@role_required("seller", "admin")
def incoming_requests():
    status = (request.args.get("status") or "").strip()
    query = ExchangeRequest.query
    if not current_user.is_admin:
        query = query.filter_by(seller_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    items = query.order_by(ExchangeRequest.updated_at.desc()).all()
    return render_template("exchanges/incoming_requests.html", requests=items, status_filter=status)


@exchange_bp.route("/outgoing")
@login_required
@role_required("buyer", "admin")
def outgoing_requests():
    status = (request.args.get("status") or "").strip()
    query = ExchangeRequest.query
    if not current_user.is_admin:
        query = query.filter_by(buyer_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    items = query.order_by(ExchangeRequest.updated_at.desc()).all()
    return render_template("exchanges/outgoing_requests.html", requests=items, status_filter=status)


@exchange_bp.route("/create/<int:listing_id>", methods=["GET", "POST"])
@login_required
@role_required("buyer", "admin")
def create_request(listing_id: int):
    listing = db.get_or_404(Listing, listing_id)
    prefill_qty = request.args.get("quantity", type=int) or min(listing.min_order_quantity, listing.quantity)

    if request.method == "POST":
        qty, qty_err = parse_positive_int(request.form.get("requested_quantity"), "Requested quantity")
        price, price_err = parse_positive_float(request.form.get("offered_price"), "Offered price")
        expected_by, date_err = parse_optional_date(request.form.get("expected_by_date"), "Expected delivery date")
        delivery_pref = (request.form.get("delivery_preference") or "Buyer Pickup").strip()
        message = (request.form.get("message") or "").strip()

        first_err = qty_err or price_err or date_err
        if first_err:
            flash(first_err, "danger")
            return render_template("exchanges/create_request.html", listing=listing, prefill_qty=prefill_qty), 400

        try:
            req = create_exchange_request(
                listing=listing,
                buyer_user=current_user,
                requested_quantity=qty,
                offered_price=price,
                message=message,
                delivery_preference=delivery_pref,
                expected_by_date=expected_by,
            )
            flash(f"Exchange request {req.reference_code} sent to seller!", "success")
            return redirect(url_for("exchange.request_details", request_id=req.id))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("exchanges/create_request.html", listing=listing, prefill_qty=qty), 400

    return render_template("exchanges/create_request.html", listing=listing, prefill_qty=prefill_qty)


@exchange_bp.route("/<int:request_id>")
@login_required
def request_details(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id) and not current_user.is_admin:
        abort(403)
    return render_template("exchanges/request_details.html", req=req)


@exchange_bp.route("/<int:request_id>/accept", methods=["POST"])
@login_required
def accept_request(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    try:
        accept_request_directly(req, current_user)
        flash(
            f"Exchange {req.reference_code} confirmed! {req.requested_quantity} units reserved.",
            "success",
        )
        return redirect_transaction_or(req, "exchange.request_details", request_id=req.id)
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("exchange.request_details", request_id=req.id))


@exchange_bp.route("/<int:request_id>/reject", methods=["POST"])
@login_required
def reject_request_view(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    reason = (request.form.get("reason") or "").strip()
    try:
        reject_request(req, current_user, reason=reason)
        flash(f"Exchange request {req.reference_code} declined.", "info")
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("exchange.request_details", request_id=req.id))


@exchange_bp.route("/<int:request_id>/cancel", methods=["POST"])
@login_required
def cancel_request_view(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    reason = (request.form.get("reason") or "").strip()
    try:
        cancel_request(req, current_user, reason=reason)
        flash(f"Exchange {req.reference_code} cancelled.", "info")
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("exchange.request_details", request_id=req.id))



@exchange_bp.route("/api/<int:request_id>/summary")
@login_required
def api_exchange_summary(request_id: int):
    """Return authorized JSON summary of an exchange request and its active hold."""
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id) and not current_user.is_admin:
        abort(403)
    return jsonify(
        {
            "id": req.id,
            "reference_code": req.reference_code,
            "status": req.status,
            "requested_quantity": req.requested_quantity,
            "offered_price": req.offered_price,
            "agreed_price": req.agreed_price,
            "has_transaction": bool(req.transaction),
        }
    )
