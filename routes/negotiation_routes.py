from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.exchange_request import ExchangeRequest
from models.negotiation import Negotiation
from services.negotiation_service import accept_offer, decline_offer, has_active_counter_offer, submit_counter_offer, summarize_negotiation_history
from utils.helpers import redirect_transaction_or
from utils.validators import parse_positive_float, parse_positive_int

negotiation_bp = Blueprint("negotiation", __name__, url_prefix="/negotiations")


@negotiation_bp.route("/<int:request_id>")
@login_required
def negotiation_room(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id) and not current_user.is_admin:
        abort(403)
    pending_offer = next((n for n in reversed(req.negotiations) if n.status == "pending"), None)
    return render_template(
        "negotiations/negotiation.html",
        req=req,
        offers=req.negotiations,
        pending_offer=pending_offer,
    )


@negotiation_bp.route("/<int:request_id>/send-offer", methods=["GET", "POST"])
@login_required
def send_offer(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id):
        abort(403)

    if request.method == "POST":
        price, price_err = parse_positive_float(request.form.get("offered_price"), "Counter-offer price")
        raw_qty = request.form.get("proposed_quantity")
        qty = req.requested_quantity
        qty_err = None
        if raw_qty and str(raw_qty).strip():
            qty, qty_err = parse_positive_int(raw_qty, "Proposed quantity")
        message = (request.form.get("message") or "").strip()

        if price_err or qty_err:
            flash(price_err or qty_err, "danger")
            return render_template("negotiations/send_offer.html", req=req), 400

        try:
            submit_counter_offer(
                exchange_request=req,
                sender_user=current_user,
                offered_price=price,
                proposed_quantity=qty,
                message=message,
            )
            flash(f"Counter-offer of ₹{price:g}/unit sent!", "success")
            return redirect(url_for("negotiation.negotiation_room", request_id=req.id))
        except (ValueError, PermissionError) as exc:
            flash(str(exc), "danger")
            return render_template("negotiations/send_offer.html", req=req), 400

    return render_template("negotiations/send_offer.html", req=req)


@negotiation_bp.route("/<int:request_id>/history")
@login_required
def offer_history(request_id: int):
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id) and not current_user.is_admin:
        abort(403)
    return render_template("negotiations/offer_history.html", req=req, offers=req.negotiations)


@negotiation_bp.route("/offer/<int:offer_id>/accept", methods=["POST"])
@login_required
def accept_offer_view(offer_id: int):
    offer = db.get_or_404(Negotiation, offer_id)
    try:
        req = accept_offer(offer, current_user)
        flash(
            f"Offer accepted! {req.requested_quantity} units confirmed at ₹{req.agreed_price:g}/unit.",
            "success",
        )
        return redirect_transaction_or(req, "negotiation.negotiation_room", request_id=offer.request_id)
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("negotiation.negotiation_room", request_id=offer.request_id))


@negotiation_bp.route("/offer/<int:offer_id>/decline", methods=["POST"])
@login_required
def decline_offer_view(offer_id: int):
    offer = db.get_or_404(Negotiation, offer_id)
    message = (request.form.get("message") or "").strip()
    try:
        decline_offer(offer, current_user, message=message)
        flash("Offer declined.", "info")
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("negotiation.negotiation_room", request_id=offer.request_id))



@negotiation_bp.route("/api/<int:request_id>/metrics")
@login_required
def api_negotiation_metrics(request_id: int):
    """Return authorized JSON negotiation offer counts and price spread metrics."""
    req = db.get_or_404(ExchangeRequest, request_id)
    if current_user.id not in (req.buyer_id, req.seller_id) and not current_user.is_admin:
        abort(403)
    summary = summarize_negotiation_history(req.negotiations)
    summary["request_id"] = req.id
    summary["active_counter"] = has_active_counter_offer(req.negotiations)
    summary["status"] = req.status
    return jsonify(summary)
