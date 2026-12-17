import secrets
from datetime import timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models import utc_now
from models.business import Business
from models.user import User
from services.notification_service import create_notification, notify_admins
from utils.helpers import log_activity
from utils.validators import is_safe_redirect_url, is_valid_email, is_valid_gst, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home_dashboard"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        role = (request.form.get("role") or "buyer").strip().lower()
        phone = (request.form.get("phone") or "").strip()

        business_name = (request.form.get("business_name") or "").strip()
        business_type = (request.form.get("business_type") or "Wholesaler").strip()
        location = (request.form.get("location") or "").strip()
        gst_number = (request.form.get("gst_number") or "").strip().upper()

        errors = []
        if not name:
            errors.append("Full name is required.")
        if not is_valid_email(email):
            errors.append("Please enter a valid business email address.")
        if role not in ("seller", "buyer"):
            errors.append("Please choose either Seller or Buyer role.")
        valid_pw, pw_err = validate_password(password)
        if not valid_pw:
            errors.append(pw_err)
        if password != confirm_password:
            errors.append("Password confirmation does not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")
        if not business_name:
            errors.append("Registered business name is required.")
        if not location:
            errors.append("Business city/location is required.")
        if gst_number and not is_valid_gst(gst_number):
            errors.append("GST / Tax Registration ID format looks invalid.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", form_data=request.form), 400

        user = User(name=name, email=email, role=role, phone=phone)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        business = Business(
            owner_id=user.id,
            business_name=business_name,
            business_type=business_type,
            location=location,
            gst_number=gst_number or None,
            contact_email=email,
            contact_phone=phone or None,
            verification_status="pending",
        )
        db.session.add(business)
        db.session.flush()

        create_notification(
            user_id=user.id,
            title="Welcome to StockSwap",
            message=f"{business_name} is registered. Upload verification documents in your business profile to unlock the Verified badge.",
            category="verification",
            link_url=url_for("business.business_profile"),
        )
        notify_admins(
            title="New Business Pending Verification",
            message=f"{business_name} ({role.title()}) in {location} registered and awaits profile verification.",
            category="verification",
            link_url=url_for("admin.verification"),
        )
        log_activity(
            user.id,
            "Registered new account and business",
            entity_type="business",
            entity_id=business.id,
            details=f"{business_name} ({role})",
        )
        db.session.commit()

        login_user(user)
        flash(f"Welcome to StockSwap, {user.name}! Your trade desk is ready.", "success")
        return redirect(url_for("dashboard.home_dashboard"))

    return render_template("auth/register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home_dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password. Please check your credentials.", "danger")
            return render_template("auth/login.html", email=email), 401

        if not user.is_active:
            flash("This account has been deactivated by an administrator.", "danger")
            return render_template("auth/login.html", email=email), 403

        user.last_login_at = utc_now()
        log_activity(user.id, "Signed in", entity_type="user", entity_id=user.id)
        db.session.commit()

        login_user(user, remember=remember)
        next_url = request.args.get("next")
        if is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard.home_dashboard"))

    return render_template("auth/login.html", email="")


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    log_activity(current_user.id, "Signed out", entity_type="user", entity_id=current_user.id, commit=True)
    logout_user()
    flash("You have been signed out cleanly.", "success")
    return redirect(url_for("dashboard.index"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    token_preview = None
    if request.method == "POST":
        action = request.form.get("action") or "request"
        if action == "request":
            email = (request.form.get("email") or "").strip().lower()
            user = User.query.filter_by(email=email).first()
            if user:
                token = secrets.token_urlsafe(12)
                user.reset_token = token
                user.reset_token_expiry = utc_now() + timedelta(hours=1)
                db.session.commit()
                token_preview = token
                flash("Password reset token generated for local verification.", "success")
            else:
                flash("If an account exists for that email, a reset token is ready.", "warning")
        elif action == "reset":
            email = (request.form.get("email") or "").strip().lower()
            token = (request.form.get("token") or "").strip()
            new_password = request.form.get("new_password") or ""
            user = User.query.filter_by(email=email, reset_token=token).first()
            valid_pw, pw_err = validate_password(new_password)
            if not user or not user.reset_token_expiry or user.reset_token_expiry < utc_now():
                flash("Reset token is invalid or expired.", "danger")
            elif not valid_pw:
                flash(pw_err, "danger")
            else:
                user.set_password(new_password)
                user.reset_token = None
                user.reset_token_expiry = None
                log_activity(user.id, "Reset password", entity_type="user", entity_id=user.id)
                db.session.commit()
                flash("Password updated successfully. You may now sign in.", "success")
                return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html", token_preview=token_preview)
