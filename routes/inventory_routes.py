from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.inventory import Inventory
from models.product import Product
from services.inventory_service import adjust_inventory, create_inventory_batch, get_business_inventory_summary
from services.listing_service import create_listing
from utils.decorators import business_required, role_required
from utils.validators import parse_optional_float, parse_positive_float, parse_positive_int

inventory_bp = Blueprint("inventory", __name__, url_prefix="/inventory")


@inventory_bp.route("/")
@login_required
@role_required("seller", "admin")
@business_required
def inventory_list():
    if current_user.is_admin:
        items = Inventory.query.order_by(Inventory.updated_at.desc()).all()
        summary = {
            "batch_count": len(items),
            "total_units": sum(i.total_quantity for i in items),
            "available_units": sum(i.available_quantity for i in items),
            "reserved_units": sum(i.reserved_quantity for i in items),
            "completed_units": sum(i.completed_quantity for i in items),
        }
    else:
        items = (
            Inventory.query.filter_by(business_id=current_user.business.id)
            .order_by(Inventory.updated_at.desc())
            .all()
        )
        summary = get_business_inventory_summary(current_user.business.id)
    return render_template("inventory/inventory.html", items=items, summary=summary)


@inventory_bp.route("/add", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def add_inventory():
    products = Product.query.filter_by(business_id=current_user.business.id).order_by(Product.product_name.asc()).all()

    if request.method == "POST":
        product_id = request.form.get("product_id")
        qty, qty_err = parse_positive_int(request.form.get("total_quantity"), "Stock quantity")
        unit_cost, cost_err = parse_optional_float(request.form.get("unit_cost"), "Unit cost")
        batch_code = request.form.get("batch_code") or ""
        warehouse_location = request.form.get("warehouse_location") or ""
        reorder_note = (request.form.get("reorder_note") or "").strip()

        product = db.session.get(Product, int(product_id)) if str(product_id).isdigit() else None
        if not product or product.business_id != current_user.business.id:
            flash("Please select a valid product from your catalog.", "danger")
            return render_template("inventory/add_inventory.html", products=products), 400
        if qty_err or cost_err:
            flash(qty_err or cost_err, "danger")
            return render_template("inventory/add_inventory.html", products=products), 400

        try:
            batch = create_inventory_batch(
                business_id=current_user.business.id,
                product=product,
                total_quantity=qty,
                actor_id=current_user.id,
                batch_code=batch_code,
                warehouse_location=warehouse_location,
                unit_cost=unit_cost,
                reorder_note=reorder_note or None,
            )

            # Optional convenience: publish immediately to marketplace if checked
            if request.form.get("publish_now"):
                exp_price, price_err = parse_positive_float(
                    request.form.get("expected_price"), "Expected listing price"
                )
                condition = (request.form.get("condition") or "New - Overstock").strip()
                if price_err:
                    flash(f"Inventory batch {batch.batch_code} saved, but listing skipped: {price_err}", "warning")
                else:
                    create_listing(
                        inventory=batch,
                        actor_id=current_user.id,
                        quantity=qty,
                        expected_price=exp_price,
                        condition=condition,
                        location=batch.warehouse_location,
                    )
                    flash(f"Batch {batch.batch_code} added and listed on the marketplace!", "success")
                    return redirect(url_for("listing.my_listings"))

            flash(f"Stock batch {batch.batch_code} ({qty} {product.unit}) registered.", "success")
            return redirect(url_for("inventory.inventory_list"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("inventory/add_inventory.html", products=products), 400

    return render_template("inventory/add_inventory.html", products=products)


@inventory_bp.route("/<int:inventory_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def edit_inventory(inventory_id: int):
    item = db.get_or_404(Inventory, inventory_id)
    if not current_user.is_admin and item.business_id != current_user.business.id:
        abort(403)

    if request.method == "POST":
        action_mode = request.form.get("adjustment_mode") or "add"
        raw_delta = request.form.get("quantity_change") or "0"
        note = (request.form.get("note") or "").strip()
        warehouse_location = (request.form.get("warehouse_location") or "").strip()
        reorder_note = (request.form.get("reorder_note") or "").strip()

        if warehouse_location:
            item.warehouse_location = warehouse_location
        item.reorder_note = reorder_note or None

        try:
            change_amt = int(str(raw_delta).strip() or "0")
        except ValueError:
            flash("Stock adjustment amount must be an integer.", "danger")
            return render_template("inventory/edit_inventory.html", item=item), 400

        if change_amt != 0:
            if action_mode == "remove" and change_amt > 0:
                delta = -change_amt
                move_type = "adjustment"
            elif action_mode == "add" and change_amt > 0:
                delta = change_amt
                move_type = "restock"
            else:
                delta = change_amt
                move_type = "restock" if delta > 0 else "adjustment"
            try:
                adjust_inventory(item, delta=delta, actor_id=current_user.id, movement_type=move_type, note=note)
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("inventory/edit_inventory.html", item=item), 400
        else:
            db.session.commit()

        flash(f"Inventory batch {item.batch_code} updated.", "success")
        return redirect(url_for("inventory.inventory_list"))

    return render_template("inventory/edit_inventory.html", item=item)


@inventory_bp.route("/<int:inventory_id>/history")
@login_required
@role_required("seller", "admin")
@business_required
def inventory_history(inventory_id: int):
    item = db.get_or_404(Inventory, inventory_id)
    if not current_user.is_admin and item.business_id != current_user.business.id:
        abort(403)
    return render_template("inventory/inventory_history.html", item=item, movements=item.movements)
