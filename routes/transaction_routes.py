from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.transaction import Transaction
from services.transaction_service import advance_transaction_status, summarize_transaction_totals
from utils.file_handler import save_uploaded_file

transaction_bp = Blueprint("transaction", __name__, url_prefix="/transactions")


@transaction_bp.route("/")
@login_required
def transactions_list():
    status = (request.args.get("status") or "").strip()
    query = Transaction.query
    if current_user.is_seller:
        query = query.filter_by(seller_id=current_user.id)
    elif current_user.is_buyer:
        query = query.filter_by(buyer_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    items = query.order_by(Transaction.created_at.desc()).all()
    return render_template("transactions/transactions.html", transactions=items, status_filter=status)


@transaction_bp.route("/<int:transaction_id>")
@login_required
def transaction_details(transaction_id: int):
    txn = db.get_or_404(Transaction, transaction_id)
    if current_user.id not in (txn.buyer_id, txn.seller_id) and not current_user.is_admin:
        abort(403)
    return render_template("transactions/transaction_details.html", txn=txn)


@transaction_bp.route("/<int:transaction_id>/confirmation")
@login_required
def exchange_confirmation(transaction_id: int):
    txn = db.get_or_404(Transaction, transaction_id)
    if current_user.id not in (txn.buyer_id, txn.seller_id) and not current_user.is_admin:
        abort(403)
    return render_template("transactions/exchange_confirmation.html", txn=txn)


@transaction_bp.route("/<int:transaction_id>/status", methods=["POST"])
@login_required
def update_status(transaction_id: int):
    txn = db.get_or_404(Transaction, transaction_id)
    new_status = (request.form.get("status") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    doc_file = request.files.get("document")
    if doc_file and doc_file.filename:
        saved = save_uploaded_file(
            doc_file,
            current_app.config["EXCHANGE_DOC_FOLDER"],
            current_app.config["ALLOWED_DOC_EXTENSIONS"],
        )
        if not saved:
            flash("Dispatch document must be PDF, PNG, JPG, WEBP, or TXT.", "danger")
            return redirect(url_for("transaction.transaction_details", transaction_id=txn.id))
        txn.document_path = saved

    try:
        advance_transaction_status(txn, new_status, current_user, notes=notes or None)
        flash(f"Transaction {txn.transaction_code} updated to '{new_status.replace('_', ' ').title()}'.", "success")
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("transaction.transaction_details", transaction_id=txn.id))



@transaction_bp.route("/api/summary")
@login_required
def api_transactions_summary():
    """Return authorized transaction rollups scoped by current user role."""
    query = Transaction.query
    if current_user.is_seller:
        query = query.filter_by(seller_id=current_user.id)
    elif current_user.is_buyer:
        query = query.filter_by(buyer_id=current_user.id)
    return jsonify(summarize_transaction_totals(query.all()))
