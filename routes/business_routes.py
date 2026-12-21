from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.business import Business
from models.inventory import Inventory
from models.listing import Listing
from services.notification_service import notify_admins
from utils.file_handler import save_uploaded_file
from services.verification_service import count_verified_businesses, summarize_verified_hubs_by_type
from utils.helpers import log_activity
from utils.validators import is_valid_gst

business_bp = Blueprint("business", __name__, url_prefix="/business")


@business_bp.route("/profile")
@login_required
def business_profile():
    business = current_user.business
    if not business and not current_user.is_admin:
        return redirect(url_for("business.edit_business"))

    active_listings_count = 0
    if business:
        active_listings_count = (
            Listing.query.join(Inventory)
            .filter(Inventory.business_id == business.id, Listing.status == "active")
            .count()
        )
    return render_template(
        "business/business_profile.html",
        business=business,
        active_listings_count=active_listings_count,
    )


@business_bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit_business():
    business = current_user.business

    if request.method == "POST":
        business_name = (request.form.get("business_name") or "").strip()
        business_type = (request.form.get("business_type") or "Wholesaler").strip()
        location = (request.form.get("location") or "").strip()
        address = (request.form.get("address") or "").strip()
        pincode = (request.form.get("pincode") or "").strip()
        gst_number = (request.form.get("gst_number") or "").strip().upper()
        contact_email = (request.form.get("contact_email") or "").strip()
        contact_phone = (request.form.get("contact_phone") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not business_name or not location:
            flash("Business name and city/location are required.", "danger")
            return render_template("business/edit_business.html", business=business), 400

        if gst_number and not is_valid_gst(gst_number):
            flash("Please provide a valid GST / tax registration format.", "danger")
            return render_template("business/edit_business.html", business=business), 400

        doc_file = request.files.get("document")
        saved_doc = None
        if doc_file and doc_file.filename:
            saved_doc = save_uploaded_file(
                doc_file,
                current_app.config["BUSINESS_DOC_FOLDER"],
                current_app.config["ALLOWED_DOC_EXTENSIONS"],
            )
            if not saved_doc:
                flash("Verification document must be PDF, PNG, JPG, WEBP, or TXT.", "danger")
                return render_template("business/edit_business.html", business=business), 400

        if not business:
            business = Business(
                owner_id=current_user.id,
                business_name=business_name,
                business_type=business_type,
                location=location,
                verification_status="pending",
            )
            db.session.add(business)

        business.business_name = business_name
        business.business_type = business_type
        business.location = location
        business.address = address or None
        business.pincode = pincode or None
        business.gst_number = gst_number or None
        business.contact_email = contact_email or current_user.email
        business.contact_phone = contact_phone or current_user.phone
        business.description = description or None
        if saved_doc:
            business.document_path = saved_doc
            if business.verification_status == "rejected":
                business.verification_status = "pending"
            notify_admins(
                title="Verification Document Uploaded",
                message=f"{business.business_name} uploaded verification credentials for review.",
                category="verification",
                link_url=url_for("admin.verification"),
            )

        db.session.flush()
        log_activity(
            current_user.id,
            "Updated business profile",
            entity_type="business",
            entity_id=business.id,
            details=business.business_name,
        )
        db.session.commit()
        flash("Business profile saved successfully.", "success")
        return redirect(url_for("business.business_profile"))

    return render_template("business/edit_business.html", business=business)


@business_bp.route("/<int:business_id>")
def business_details(business_id: int):
    business = db.get_or_404(Business, business_id)
    listings = (
        Listing.query.join(Inventory)
        .filter(Inventory.business_id == business.id, Listing.status == "active", Listing.quantity > 0)
        .order_by(Listing.created_at.desc())
        .all()
    )
    return render_template(
        "business/business_details.html",
        business=business,
        listings=listings,
    )



@business_bp.route("/api/verified-count")
@login_required
def api_verified_business_count():
    """Return total verified suppliers and buyers on StockSwap."""
    return jsonify({"verified_businesses": count_verified_businesses()})



@business_bp.route("/api/verified-hubs")
@login_required
def api_verified_hubs_breakdown():
    """Return distribution of verified trade hubs grouped by business type and city."""
    hubs = Business.query.filter_by(verification_status="verified").all()
    payload = summarize_verified_hubs_by_type(hubs)
    payload["city_count"] = len(payload["cities"])
    return jsonify(payload)
