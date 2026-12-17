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


def business_required(func):
    """Ensure the authenticated user has registered a business profile before proceeding."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.is_admin:
            return func(*args, **kwargs)
        if not current_user.business:
            flash("Please complete your business profile first to continue.", "warning")
            return redirect(url_for("business.edit_business"))
        return func(*args, **kwargs)

    return wrapper


def verified_business_required(func):
    """Ensure the authenticated user's business profile has been verified by an admin."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.is_admin:
            return func(*args, **kwargs)
        if not current_user.business:
            flash("Please register your business profile first.", "warning")
            return redirect(url_for("business.edit_business"))
        if not current_user.business.is_verified:
            flash("This action requires an admin-verified business profile.", "warning")
            return redirect(url_for("business.business_profile"))
        return func(*args, **kwargs)

    return wrapper
