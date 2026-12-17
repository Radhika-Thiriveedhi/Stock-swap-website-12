from functools import wraps

from flask import abort, flash, redirect, url_for
from flask_login import current_user


def role_required(*roles):
    """Restrict route access to authenticated, active users matching allowed roles."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if not current_user.is_active:
                flash("Your account has been deactivated. Contact an administrator.", "danger")
                return redirect(url_for("auth.login"))
            if current_user.role not in roles:
                abort(403)
            return func(*args, **kwargs)

        return wrapper

    return decorator


def _business_decorator(require_verified: bool):
    """Build decorator verifying business profile existence and optional admin approval."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.is_admin:
                return func(*args, **kwargs)
            if not current_user.business:
                flash("Please complete your business profile first to continue.", "warning")
                return redirect(url_for("business.edit_business"))
            if require_verified and not current_user.business.is_verified:
                flash("This action requires an admin-verified business profile.", "warning")
                return redirect(url_for("business.business_profile"))
            return func(*args, **kwargs)

        return wrapper

    return decorator


business_required = _business_decorator(require_verified=False)
verified_business_required = _business_decorator(require_verified=True)
