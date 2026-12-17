from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models.category import Category
from models.product import Product
from utils.decorators import business_required, role_required
from utils.file_handler import save_uploaded_file
from utils.helpers import generate_code, log_activity
from utils.validators import parse_optional_float

product_bp = Blueprint("product", __name__, url_prefix="/products")


@product_bp.route("/")
@login_required
@role_required("seller", "admin")
@business_required
def list_products():
    if current_user.is_admin:
        products = Product.query.order_by(Product.created_at.desc()).all()
    else:
        products = (
            Product.query.filter_by(business_id=current_user.business.id)
            .order_by(Product.created_at.desc())
            .all()
        )
    return render_template("products/products.html", products=products)


def _parse_product_form_fields():
    """Extract and sanitize common catalog fields from product add/edit forms."""
    return {
        "product_name": (request.form.get("product_name") or "").strip(),
        "sku": (request.form.get("sku") or "").strip().upper(),
        "category_id": request.form.get("category_id"),
        "unit": (request.form.get("unit") or "units").strip(),
        "description": (request.form.get("description") or "").strip(),
        "raw_mrp": request.form.get("reference_mrp"),
    }


@product_bp.route("/add", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def add_product():
    categories = Category.query.order_by(Category.category_name.asc()).all()

    if request.method == "POST":
        fields = _parse_product_form_fields()
        product_name, sku, category_id = fields["product_name"], fields["sku"], fields["category_id"]
        unit, description, mrp_raw = fields["unit"], fields["description"], fields["raw_mrp"]

        if not product_name or not category_id:
            flash("Product name and category are required.", "danger")
            return render_template("products/add_product.html", categories=categories), 400

        category = db.session.get(Category, int(category_id)) if str(category_id).isdigit() else None
        if not category:
            flash("Selected category was not found.", "danger")
            return render_template("products/add_product.html", categories=categories), 400

        ref_mrp, mrp_err = parse_optional_float(mrp_raw, "Reference MRP")
        if mrp_err:
            flash(mrp_err, "danger")
            return render_template("products/add_product.html", categories=categories), 400

        image_file = request.files.get("image")
        image_path = None
        if image_file and image_file.filename:
            image_path = save_uploaded_file(
                image_file,
                current_app.config["PRODUCT_IMAGE_FOLDER"],
                current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
            )
            if not image_path:
                flash("Product image must be PNG, JPG, JPEG, WEBP, or GIF.", "danger")
                return render_template("products/add_product.html", categories=categories), 400

        business_id = current_user.business.id
        product = Product(
            business_id=business_id,
            product_name=product_name,
            sku=sku or generate_code("SKU", 5),
            category_id=category.id,
            description=description or None,
            unit=unit,
            reference_mrp=ref_mrp,
            image_path=image_path,
        )
        db.session.add(product)
        db.session.flush()
        log_activity(
            current_user.id,
            "Added catalog product",
            entity_type="product",
            entity_id=product.id,
            details=f"{product.product_name} ({product.sku})",
        )
        db.session.commit()
        flash(f"Product '{product.product_name}' added to your catalog.", "success")
        return redirect(url_for("product.product_details", product_id=product.id))

    return render_template("products/add_product.html", categories=categories)


@product_bp.route("/<int:product_id>")
@login_required
def product_details(product_id: int):
    product = db.get_or_404(Product, product_id)
    if current_user.is_seller and current_user.business and product.business_id != current_user.business.id:
        abort(403)
    return render_template("products/product_details.html", product=product)


@product_bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("seller", "admin")
@business_required
def edit_product(product_id: int):
    product = db.get_or_404(Product, product_id)
    if not current_user.is_admin and product.business_id != current_user.business.id:
        abort(403)
    categories = Category.query.order_by(Category.category_name.asc()).all()

    if request.method == "POST":
        fields = _parse_product_form_fields()
        product_name, sku, category_id = fields["product_name"], fields["sku"], fields["category_id"]
        unit, description = fields["unit"], fields["description"]
        ref_mrp, mrp_err = parse_optional_float(fields["raw_mrp"], "Reference MRP")

        if not product_name or mrp_err:
            flash(mrp_err or "Product name is required.", "danger")
            return render_template("products/edit_product.html", product=product, categories=categories), 400

        category = db.session.get(Category, int(category_id)) if str(category_id).isdigit() else None
        if not category:
            flash("Invalid category selected.", "danger")
            return render_template("products/edit_product.html", product=product, categories=categories), 400

        image_file = request.files.get("image")
        if image_file and image_file.filename:
            saved_img = save_uploaded_file(
                image_file,
                current_app.config["PRODUCT_IMAGE_FOLDER"],
                current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
            )
            if not saved_img:
                flash("Unsupported image format.", "danger")
                return render_template("products/edit_product.html", product=product, categories=categories), 400
            product.image_path = saved_img

        product.product_name = product_name
        product.sku = sku or product.sku
        product.category_id = category.id
        product.unit = unit
        product.description = description or None
        product.reference_mrp = ref_mrp

        log_activity(current_user.id, "Edited product", entity_type="product", entity_id=product.id)
        db.session.commit()
        flash("Product details updated.", "success")
        return redirect(url_for("product.product_details", product_id=product.id))

    return render_template("products/edit_product.html", product=product, categories=categories)


@product_bp.route("/<int:product_id>/delete", methods=["POST"])
@login_required
@role_required("seller", "admin")
@business_required
def delete_product(product_id: int):
    product = db.get_or_404(Product, product_id)
    if not current_user.is_admin and product.business_id != current_user.business.id:
        abort(403)

    has_reserved = any(inv.reserved_quantity > 0 or inv.completed_quantity > 0 for inv in product.inventory_items)
    if has_reserved:
        flash("Cannot delete a product that has reserved or completed trade history.", "warning")
        return redirect(url_for("product.product_details", product_id=product.id))

    name = product.product_name
    db.session.delete(product)
    log_activity(current_user.id, "Deleted product", entity_type="product", entity_id=product_id, details=name)
    db.session.commit()
    flash(f"Removed product '{name}'.", "success")
    return redirect(url_for("product.list_products"))
