import csv
import os
from collections import defaultdict

from flask import current_app

from models.business import Business
from models.category import Category
from models.exchange_request import ExchangeRequest
from models.inventory import Inventory
from models.listing import Listing, ListingReport
from models.transaction import Transaction
from models.user import User
from utils.helpers import generate_code, sanitize_csv_cell


def get_platform_overview_metrics() -> dict:
    """Compute platform-wide KPIs and Chart.js datasets for admins and public reports."""
    users_count = User.query.count()
    businesses_count = Business.query.count()
    verified_businesses = Business.query.filter_by(verification_status="verified").count()
    pending_verifications = Business.query.filter_by(verification_status="pending").count()
    active_listings = Listing.query.filter_by(status="active").count()
    reported_listings = ListingReport.query.filter_by(status="open").count()
    total_requests = ExchangeRequest.query.count()
    confirmed_or_completed = Transaction.query.filter(
        Transaction.status.in_(["confirmed", "in_transit", "completed"])
    ).all()

    gmv = round(sum(t.total_amount for t in confirmed_or_completed), 2)
    units_exchanged = sum(t.final_quantity for t in confirmed_or_completed)

    # Category breakdown of active surplus units & value
    cat_stats = defaultdict(lambda: {"listings": 0, "units": 0, "value": 0.0})
    for lst in Listing.query.filter_by(status="active").all():
        cat_name = lst.product.category.category_name if lst.product and lst.product.category else "Other"
        cat_stats[cat_name]["listings"] += 1
        cat_stats[cat_name]["units"] += lst.quantity
        cat_stats[cat_name]["value"] += lst.total_lot_value

    status_counts = defaultdict(int)
    for req in ExchangeRequest.query.all():
        status_counts[req.status] += 1

    return {
        "users_count": users_count,
        "businesses_count": businesses_count,
        "verified_businesses": verified_businesses,
        "pending_verifications": pending_verifications,
        "active_listings": active_listings,
        "reported_listings": reported_listings,
        "total_requests": total_requests,
        "transactions_count": len(confirmed_or_completed),
        "gmv": gmv,
        "units_exchanged": units_exchanged,
        "category_labels": list(cat_stats.keys()),
        "category_units": [v["units"] for v in cat_stats.values()],
        "category_values": [round(v["value"], 2) for v in cat_stats.values()],
        "status_labels": list(status_counts.keys()),
        "status_counts": list(status_counts.values()),
    }


def get_seller_report_data(business_id: int) -> dict:
    """Compute inventory health, stock liquidation value, and sales insights for a seller."""
    inventories = Inventory.query.filter_by(business_id=business_id).all()
    listings = (
        Listing.query.join(Inventory)
        .filter(Inventory.business_id == business_id)
        .all()
    )
    txns = Transaction.query.filter_by(seller_business_id=business_id).all()
    active_txns = [t for t in txns if t.status in ("confirmed", "in_transit", "completed")]

    total_available = sum(i.available_quantity for i in inventories)
    total_reserved = sum(i.reserved_quantity for i in inventories)
    total_completed = sum(i.completed_quantity for i in inventories)
    revenue = round(sum(t.total_amount for t in active_txns), 2)
    listed_value = round(sum(l.total_lot_value for l in listings if l.status == "active"), 2)

    by_category = defaultdict(float)
    for lst in listings:
        if lst.status == "active" and lst.product and lst.product.category:
            by_category[lst.product.category.category_name] += lst.total_lot_value

    return {
        "inventories": inventories,
        "listings": listings,
        "transactions": txns,
        "total_available": total_available,
        "total_reserved": total_reserved,
        "total_completed": total_completed,
        "revenue": revenue,
        "listed_value": listed_value,
        "category_labels": list(by_category.keys()),
        "category_values": [round(v, 2) for v in by_category.values()],
    }


def get_buyer_report_data(user_id: int) -> dict:
    """Compute procurement volume, savings vs MSRP, and request metrics for a buyer."""
    requests = ExchangeRequest.query.filter_by(buyer_id=user_id).all()
    txns = Transaction.query.filter_by(buyer_id=user_id).all()
    active_txns = [t for t in txns if t.status in ("confirmed", "in_transit", "completed")]

    total_spend = round(sum(t.total_amount for t in active_txns), 2)
    total_units = sum(t.final_quantity for t in active_txns)
    estimated_savings = 0.0
    spend_by_category = defaultdict(float)

    for t in active_txns:
        anchor = t.listing.anchor_price if t.listing else None
        if anchor and anchor > t.final_price:
            estimated_savings += (anchor - t.final_price) * t.final_quantity
        cat_name = (
            t.listing.product.category.category_name
            if t.listing and t.listing.product and t.listing.product.category
            else "Other"
        )
        spend_by_category[cat_name] += t.total_amount

    return {
        "requests": requests,
        "transactions": txns,
        "total_spend": total_spend,
        "total_units": total_units,
        "estimated_savings": round(estimated_savings, 2),
        "category_labels": list(spend_by_category.keys()),
        "category_values": [round(v, 2) for v in spend_by_category.values()],
    }


def export_report_csv(report_type: str, user) -> str:
    """Generate a CSV report inside exports/reports/ and return its file path."""
    export_dir = current_app.config["REPORT_EXPORT_FOLDER"]
    os.makedirs(export_dir, exist_ok=True)
    filename = f"stockswap_{report_type}_{generate_code('RPT', 4)}.csv"
    filepath = os.path.join(export_dir, filename)

    with open(filepath, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if report_type == "inventory":
            writer.writerow(
                ["Batch Code", "Product", "Category", "Business", "Total Qty", "Available", "Reserved", "Completed", "Unit"]
            )
            query = Inventory.query
            if user.is_seller and user.business:
                query = query.filter_by(business_id=user.business.id)
            for inv in query.all():
                writer.writerow(
                    [
                        sanitize_csv_cell(inv.batch_code),
                        sanitize_csv_cell(inv.product.product_name),
                        sanitize_csv_cell(inv.product.category.category_name),
                        sanitize_csv_cell(inv.business.business_name),
                        inv.total_quantity,
                        inv.available_quantity,
                        inv.reserved_quantity,
                        inv.completed_quantity,
                        sanitize_csv_cell(inv.product.unit),
                    ]
                )
        else:
            writer.writerow(
                ["Transaction Code", "Product", "Seller", "Buyer", "Quantity", "Unit Price (INR)", "Total (INR)", "Status"]
            )
            query = Transaction.query
            if user.is_seller:
                query = query.filter_by(seller_id=user.id)
            elif user.is_buyer:
                query = query.filter_by(buyer_id=user.id)
            for txn in query.all():
                writer.writerow(
                    [
                        sanitize_csv_cell(txn.transaction_code),
                        sanitize_csv_cell(txn.listing.product.product_name if txn.listing and txn.listing.product else ""),
                        sanitize_csv_cell(txn.seller_business.business_name if txn.seller_business else txn.seller.name),
                        sanitize_csv_cell(txn.buyer_business.business_name if txn.buyer_business else txn.buyer.name),
                        txn.final_quantity,
                        txn.final_price,
                        txn.total_amount,
                        sanitize_csv_cell(txn.status),
                    ]
                )

    return filepath



def classify_fulfillment_tier(completed_units: int, total_units: int) -> str:
    """Classify inventory sell-through performance into executive tiers."""
    if not total_units or total_units <= 0:
        return "Unallocated"
    pct = (completed_units / total_units) * 100.0
    if pct >= 70:
        return "High Velocity"
    if pct >= 30:
        return "Steady"
    return "Early Stage"



def summarize_marketplace_liquidity(listings: list) -> dict:
    """Aggregate unit totals, verified lot count, and open liquidity value across lots."""
    active = [lst for lst in listings if getattr(lst, "status", "") == "active" and getattr(lst, "quantity", 0) > 0]
    total_units = sum(lst.quantity for lst in active)
    total_value = round(sum(lst.quantity * float(lst.expected_price or 0) for lst in active), 2)
    verified_lots = sum(1 for lst in active if getattr(lst, "business", None) and getattr(lst.business, "is_verified", False))
    return {
        "active_lot_count": len(active),
        "verified_lot_count": verified_lots,
        "total_available_units": total_units,
        "total_open_value": total_value,
    }



def clamp_pagination_limit(limit, minimum: int = 1, maximum: int = 100, default: int = 20) -> int:
    """Clamp API pagination size cleanly between safe bounds."""
    try:
        val = int(limit)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, val))
