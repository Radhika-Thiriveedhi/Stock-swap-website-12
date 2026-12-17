import re
import uuid

from flask import has_request_context, redirect, request, url_for

from extensions import db
from models.activity_log import ActivityLog


def format_currency(amount, symbol: str = "₹") -> str:
    """Format numeric monetary values cleanly (e.g. ₹1,610 or ₹23.50)."""
    if amount is None:
        return f"{symbol}0"
    value = float(amount)
    if value.is_integer():
        return f"{symbol}{int(value):,}"
    return f"{symbol}{value:,.2f}"


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", text or "").strip().lower()
    return re.sub(r"[\s_-]+", "-", cleaned)


def generate_code(prefix: str, length: int = 6) -> str:
    token = uuid.uuid4().hex[:length].upper()
    return f"{prefix}-{token}"


def log_activity(
    user_id,
    action: str,
    entity_type: str = None,
    entity_id: int = None,
    details: str = None,
    commit: bool = False,
) -> ActivityLog:
    """Record a platform audit log entry."""
    ip_addr = request.remote_addr if has_request_context() else None
    entry = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_addr,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry



def sanitize_csv_cell(value) -> str:
    """Neutralize spreadsheet formula triggers on leading =, +, -, @, tab, or CR."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text



def redirect_transaction_or(req, fallback_endpoint: str, **fallback_kwargs):
    """Redirect to the confirmed transaction summary when created, else fallback view."""
    if getattr(req, "transaction", None):
        return redirect(url_for("transaction.exchange_confirmation", transaction_id=req.transaction.id))
    return redirect(url_for(fallback_endpoint, **fallback_kwargs))
