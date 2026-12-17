from flask import Blueprint, jsonify, render_template, request

from extensions import db
from models.category import Category
from models.inventory import Inventory
from models.listing import Listing
from models.product import Product
from services.stock_matching import find_matching_listings, find_split_lot_suggestions

search_bp = Blueprint("search", __name__, url_prefix="/search")

CONDITIONS = [
    "New - Overstock",
    "Open Box",
    "Seasonal Surplus",
    "New - Packaging Damage",
    "Refurbished",
    "Near Expiry",
]


@search_bp.route("/")
def search_page():
    categories = Category.query.order_by(Category.category_name.asc()).all()
    recent_listings = (
        Listing.query.filter_by(status="active")
        .filter(Listing.quantity > 0)
        .order_by(Listing.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        "search/search.html",
        categories=categories,
        conditions=CONDITIONS,
        recent_listings=recent_listings,
    )


@search_bp.route("/results")
def search_results():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    location = (request.args.get("location") or "").strip()
    condition = (request.args.get("condition") or "").strip()
    min_qty = request.args.get("min_qty", type=int)
    max_price = request.args.get("max_price", type=float)

    query = (
        Listing.query.join(Inventory)
        .join(Product)
        .filter(Listing.status == "active", Listing.quantity > 0)
    )
    if q:
        like_term = f"%{q}%"
        query = query.filter(
            db.or_(
                Product.product_name.ilike(like_term),
                Product.description.ilike(like_term),
                Product.sku.ilike(like_term),
            )
        )
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if location:
        query = query.filter(Listing.location.ilike(f"%{location}%"))
    if condition:
        query = query.filter(Listing.condition == condition)
    if min_qty:
        query = query.filter(Listing.quantity >= min_qty)
    if max_price:
        query = query.filter(Listing.expected_price <= max_price)

    results = query.order_by(Listing.expected_price.asc()).all()
    categories = Category.query.order_by(Category.category_name.asc()).all()

    return render_template(
        "search/search_results.html",
        results=results,
        categories=categories,
        conditions=CONDITIONS,
        params={
            "q": q,
            "category_id": category_id,
            "location": location,
            "condition": condition,
            "min_qty": min_qty,
            "max_price": max_price,
        },
    )


@search_bp.route("/match")
def matching_listings():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    desired_quantity = request.args.get("quantity", type=int)
    location = (request.args.get("location") or "").strip()
    max_price = request.args.get("max_price", type=float)
    condition = (request.args.get("condition") or "").strip()
    verified_only = request.args.get("verified_only") == "1"

    matches = find_matching_listings(
        query=q,
        category_id=category_id,
        desired_quantity=desired_quantity,
        location=location,
        max_price=max_price,
        condition=condition,
        verified_only=verified_only,
    )
    split_plan = find_split_lot_suggestions(matches, desired_quantity) if desired_quantity else None
    categories = Category.query.order_by(Category.category_name.asc()).all()

    return render_template(
        "search/matching_listings.html",
        matches=matches,
        split_plan=split_plan,
        categories=categories,
        conditions=CONDITIONS,
        params={
            "q": q,
            "category_id": category_id,
            "quantity": desired_quantity,
            "location": location,
            "max_price": max_price,
            "condition": condition,
            "verified_only": verified_only,
        },
    )


@search_bp.route("/api/match")
def api_match():
    """JSON endpoint powering dynamic Smart Stock Matching filters."""
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    desired_quantity = request.args.get("quantity", type=int)
    location = (request.args.get("location") or "").strip()
    max_price = request.args.get("max_price", type=float)
    condition = (request.args.get("condition") or "").strip()
    verified_only = request.args.get("verified_only") == "1"

    matches = find_matching_listings(
        query=q,
        category_id=category_id,
        desired_quantity=desired_quantity,
        location=location,
        max_price=max_price,
        condition=condition,
        verified_only=verified_only,
    )

    payload = [
        {
            "listing_id": m["listing"].id,
            "listing_code": m["listing"].listing_code,
            "product_name": m["listing"].product.product_name,
            "business_name": m["listing"].business.business_name,
            "location": m["listing"].location,
            "quantity": m["listing"].quantity,
            "unit": m["listing"].product.unit,
            "expected_price": m["listing"].expected_price,
            "condition": m["listing"].condition,
            "verified": m["listing"].business.is_verified,
            "total_score": m["total_score"],
            "grade": m["grade"],
            "fulfillment_pct": m["fulfillment_pct"],
            "distance_km": m["distance_km"],
            "reasons": m["reasons"],
            "breakdown": m["breakdown"],
        }
        for m in matches
    ]
    return jsonify({"count": len(payload), "matches": payload})
