from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.category import Category
from models.inventory import Inventory
from models.listing import Listing
from models.product import Product
from services.listing_service import compute_listing_liquidity, create_listing, filter_active_listings, is_bulk_ready_listing, report_listing, update_listing
from utils.decorators import business_required, role_required
from utils.validators import parse_optional_date, parse_optional_float, parse_positive_float, parse_positive_int

listing_bp = Blueprint("listing", __name__, url_prefix="/listings")

LISTING_CONDITIONS = [
    "New - Overstock",
    "Open Box",
    "Seasonal Surplus",
    "New - Packaging Damage",
    "Refurbished",
    "Near Expiry",
]


@listing_bp.route("/")
def listings():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    location = (request.args.get("location") or "").strip()
    condition = (request.args.get("condition") or "").strip()
    sort_by = request.args.get("sort") or "newest"

    all_listings = filter_active_listings(
        q=q,
        category_id=category_id,
        location=location,
        condition=condition,
        sort_by=sort_by,
        include_location_in_q=True,
    )
    categories = Category.query.order_by(Category.category_name.asc()).all()
    return render_template(
        "listings/listings.html",
        listings=all_listings,
        categories=categories,
        conditions=LISTING_CONDITIONS,
        filters={"q": q, "category_id": category_id, "location": location, "condition": condition, "sort": sort_by},
    )


@listing_bp.route("/my")
@login_required
@role_required("seller", "admin")
@business_required
def my_listings():
    status_filter = (request.args.get("status") or "").strip()
    query = Listing.query.join(Inventory)
    if not current_user.is_admin:
        query = query.filter(Inventory.business_id == current_user.business.id)
    if status_filter:
        query = query.filter(Listing.status == status_filter)
    items = query.order_by(Listing.created_at.desc()).all()
    return render_template("listings/my_listings.html", listings=items, status_filter=status_filter)


@listing_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def create_listing_view():
    inventories = (
        Inventory.query.filter_by(business_id=current_user.business.id)
        .filter(Inventory.available_quantity > 0)
        .order_by(Inventory.created_at.desc())
        .all()
    )
    preselected_inventory_id = request.args.get("inventory_id", type=int)

    if request.method == "POST":
        inv_id = request.form.get("inventory_id")
        inventory = db.session.get(Inventory, int(inv_id)) if str(inv_id).isdigit() else None
        if not inventory or (not current_user.is_admin and inventory.business_id != current_user.business.id):
            flash("Please choose a valid inventory batch.", "danger")
            return render_template(
                "listings/create_listing.html",
                inventories=inventories,
                conditions=LISTING_CONDITIONS,
                preselected_inventory_id=preselected_inventory_id,
            ), 400

        qty, qty_err = parse_positive_int(request.form.get("quantity"), "Listing quantity")
        moq, moq_err = parse_positive_int(request.form.get("min_order_quantity") or 1, "Minimum order quantity")
        exp_price, price_err = parse_positive_float(request.form.get("expected_price"), "Expected unit price")
        orig_price, orig_err = parse_optional_float(request.form.get("original_price"), "Original price")
        expiry_date, date_err = parse_optional_date(request.form.get("expiry_date"), "Expiry date")
        condition = (request.form.get("condition") or "New - Overstock").strip()
        location = (request.form.get("location") or inventory.warehouse_location or current_user.business.location).strip()
        notes = (request.form.get("notes") or "").strip()

        first_err = qty_err or moq_err or price_err or orig_err or date_err
        if first_err:
            flash(first_err, "danger")
            return render_template(
                "listings/create_listing.html",
                inventories=inventories,
                conditions=LISTING_CONDITIONS,
                preselected_inventory_id=inventory.id,
            ), 400

        try:
            created = create_listing(
                inventory=inventory,
                actor_id=current_user.id,
                quantity=qty,
                expected_price=exp_price,
                condition=condition,
                location=location,
                min_order_quantity=moq,
                original_price=orig_price,
                expiry_date=expiry_date,
                notes=notes or None,
            )
            flash(f"Listing {created.listing_code} is now live on the StockSwap marketplace!", "success")
            return redirect(url_for("listing.listing_details", listing_id=created.id))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "listings/create_listing.html",
                inventories=inventories,
                conditions=LISTING_CONDITIONS,
                preselected_inventory_id=inventory.id,
            ), 400

    return render_template(
        "listings/create_listing.html",
        inventories=inventories,
        conditions=LISTING_CONDITIONS,
        preselected_inventory_id=preselected_inventory_id,
    )


@listing_bp.route("/<int:listing_id>")
def listing_details(listing_id: int):
    listing = db.get_or_404(Listing, listing_id)
    listing.views_count = (listing.views_count or 0) + 1
    db.session.commit()

    similar_listings = (
        Listing.query.join(Inventory)
        .join(Product)
        .filter(
            Listing.id != listing.id,
            Listing.status == "active",
            Listing.quantity > 0,
            Product.category_id == listing.product.category_id,
        )
        .limit(3)
        .all()
    )
    return render_template(
        "listings/listing_details.html",
        listing=listing,
        similar_listings=similar_listings,
    )


@listing_bp.route("/<int:listing_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def edit_listing(listing_id: int):
    listing = db.get_or_404(Listing, listing_id)
    if not current_user.is_admin and listing.business.id != current_user.business.id:
        abort(403)

    if request.method == "POST":
        qty, qty_err = parse_positive_int(request.form.get("quantity"), "Quantity")
        moq, moq_err = parse_positive_int(request.form.get("min_order_quantity") or 1, "Minimum order quantity")
        exp_price, price_err = parse_positive_float(request.form.get("expected_price"), "Expected unit price")
        orig_price, orig_err = parse_optional_float(request.form.get("original_price"), "Original price")
        expiry_date, date_err = parse_optional_date(request.form.get("expiry_date"), "Expiry date")
        condition = (request.form.get("condition") or listing.condition).strip()
        location = (request.form.get("location") or listing.location).strip()
        notes = (request.form.get("notes") or "").strip()
        status = (request.form.get("status") or listing.status).strip()

        first_err = qty_err or moq_err or price_err or orig_err or date_err
        if first_err:
            flash(first_err, "danger")
            return render_template("listings/edit_listing.html", listing=listing, conditions=LISTING_CONDITIONS), 400

        try:
            update_listing(
                listing=listing,
                actor_id=current_user.id,
                quantity=qty,
                expected_price=exp_price,
                condition=condition,
                location=location,
                min_order_quantity=moq,
                original_price=orig_price,
                expiry_date=expiry_date,
                notes=notes or None,
                status=status,
            )
            flash("Listing updated successfully.", "success")
            return redirect(url_for("listing.listing_details", listing_id=listing.id))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("listings/edit_listing.html", listing=listing, conditions=LISTING_CONDITIONS), 400

    return render_template("listings/edit_listing.html", listing=listing, conditions=LISTING_CONDITIONS)


@listing_bp.route("/<int:listing_id>/toggle-status", methods=["POST"])
@login_required
@role_required("seller", "admin")
def toggle_listing_status(listing_id: int):
    listing = db.get_or_404(Listing, listing_id)
    if not current_user.is_admin and (not current_user.business or listing.business.id != current_user.business.id):
        abort(403)
    if listing.status == "suspended":
        flash("Suspended listings can only be reviewed by an administrator.", "warning")
    elif listing.status == "active":
        listing.status = "paused"
        db.session.commit()
        flash("Listing paused.", "info")
    elif listing.status == "paused" and listing.quantity > 0:
        listing.status = "active"
        db.session.commit()
        flash("Listing re-activated.", "success")
    return redirect(url_for("listing.my_listings"))


@listing_bp.route("/<int:listing_id>/report", methods=["POST"])
@login_required
def report_listing_view(listing_id: int):
    listing = db.get_or_404(Listing, listing_id)
    reason = (request.form.get("reason") or "Inaccurate stock details").strip()
    details = (request.form.get("details") or "").strip()
    report_listing(listing, current_user.id, reason, details)
    flash("Thank you. Our compliance team has been notified and will review this listing.", "success")
    return redirect(url_for("listing.listing_details", listing_id=listing.id))



@listing_bp.route("/api/filter")
@login_required
def api_filter_listings():
    """Return active filtered surplus lots serialized for automation and widgets."""
    items = filter_active_listings(
        q=(request.args.get("q") or "").strip(),
        category_id=request.args.get("category_id", type=int),
        location=(request.args.get("location") or "").strip(),
        condition=(request.args.get("condition") or "").strip(),
        sort_by=request.args.get("sort") or "newest",
    )
    return jsonify(
        {
            "count": len(items),
            "listings": [
                {
                    "id": lst.id,
                    "listing_code": lst.listing_code,
                    "product_name": lst.product.product_name if lst.product else "",
                    "quantity": lst.quantity,
                    "expected_price": lst.expected_price,
                    "location": lst.location,
                }
                for lst in items
            ],
        }
    )



@listing_bp.route("/api/<int:listing_id>/liquidity")
@login_required
def api_listing_liquidity(listing_id: int):
    """Return live JSON liquidity ratios and bulk readiness flag for a lot."""
    lst = db.get_or_404(Listing, listing_id)
    payload = compute_listing_liquidity(lst)
    payload["bulk_ready"] = is_bulk_ready_listing(lst)
    payload["status"] = lst.status
    return jsonify(payload)
