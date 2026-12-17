import math
import re

from models.listing import Listing


# Built-in coordinate lookup for realistic B2B proximity calculations without external APIs
CITY_COORDINATES = {
    "mumbai": (19.0760, 72.8777),
    "navi mumbai": (19.0330, 73.0297),
    "thane": (19.2183, 72.9781),
    "pune": (18.5204, 73.8567),
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "mysuru": (12.2958, 76.6394),
    "hosur": (12.7409, 77.8253),
    "hyderabad": (17.3850, 78.4867),
    "secunderabad": (17.4399, 78.4983),
    "vijayawada": (16.5062, 80.6480),
    "visakhapatnam": (17.6868, 83.2185),
    "chennai": (13.0827, 80.2707),
    "coimbatore": (11.0168, 76.9558),
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "gurugram": (28.4595, 77.0266),
    "gurgaon": (28.4595, 77.0266),
    "noida": (28.5355, 77.3910),
    "faridabad": (28.4089, 77.3178),
    "ahmedabad": (23.0225, 72.5714),
    "surat": (21.1702, 72.8311),
    "vadodara": (22.3072, 73.1812),
    "jaipur": (26.9124, 75.7873),
    "kolkata": (22.5726, 88.3639),
    "indore": (22.7196, 75.8577),
    "nagpur": (21.1458, 79.0882),
    "kochi": (9.9312, 76.2673),
    "chandigarh": (30.7333, 76.7794),
    "seattle": (47.6062, -122.3321),
    "tacoma": (47.2529, -122.4443),
    "portland": (45.5152, -122.6784),
}

CONDITION_WEIGHTS = {
    "New - Overstock": 8.0,
    "Open Box": 6.8,
    "Seasonal Surplus": 6.5,
    "New - Packaging Damage": 6.0,
    "Refurbished": 5.0,
    "Near Expiry": 4.2,
}


def _normalize_token(token: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]", "", token.lower())
    if len(cleaned) > 4 and cleaned.endswith("ies"):
        return cleaned[:-3] + "y"
    if len(cleaned) > 3 and cleaned.endswith("es"):
        return cleaned[:-2]
    if len(cleaned) > 3 and cleaned.endswith("s"):
        return cleaned[:-1]
    return cleaned


def _tokenize(text: str) -> set:
    if not text:
        return set()
    return {_normalize_token(part) for part in re.split(r"[\s,./_-]+", text) if part.strip()}


def _extract_city(location_str: str) -> str:
    if not location_str:
        return ""
    return location_str.split(",")[0].strip().lower()


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def _score_relevance(listing: Listing, query: str, category_id: int = None):
    """Score product name, SKU, description, and category alignment (max 35 pts)."""
    product = listing.product
    if not product:
        return 0.0, []

    reasons = []
    score = 0.0

    if query and query.strip():
        q_lower = query.strip().lower()
        name_lower = product.product_name.lower()
        desc_lower = (product.description or "").lower()
        sku_lower = (product.sku or "").lower()

        if q_lower == name_lower:
            score += 25.0
            reasons.append("Exact product name match")
        elif q_lower in name_lower:
            score += 22.0
            reasons.append("Direct product title match")
        else:
            q_tokens = _tokenize(query)
            doc_tokens = (
                _tokenize(product.product_name)
                | _tokenize(product.description or "")
                | _tokenize(product.category.category_name if product.category else "")
            )
            if q_tokens:
                overlap = len(q_tokens & doc_tokens) / len(q_tokens)
                score += round(22.0 * overlap, 1)
                if overlap >= 0.7:
                    reasons.append("Strong keyword alignment")
                elif overlap > 0:
                    reasons.append("Partial keyword match")
                elif q_lower in desc_lower or q_lower in sku_lower:
                    score += 12.0
                    reasons.append("Matched in SKU or description")
    else:
        score += 22.0

    if category_id:
        if product.category_id == category_id:
            score += 10.0
            reasons.append(f"Category: {product.category.category_name}")
    else:
        score += 8.0

    return min(35.0, round(score, 1)), reasons


def _score_quantity(listing: Listing, desired_quantity: int = None):
    """Score lot availability against buyer's requested quantity (max 25 pts)."""
    if not desired_quantity or desired_quantity <= 0:
        qty_score = 20.0 if listing.quantity >= 10 else 15.0
        return qty_score, 100.0, [f"{listing.quantity} {listing.product.unit} ready to ship"]

    if listing.quantity >= desired_quantity:
        # Favor well-sized lots without extreme overstock mismatch
        ratio = listing.quantity / desired_quantity
        tight_bonus = 2.0 if ratio <= 3.0 else 0.5
        if desired_quantity < listing.min_order_quantity:
            return 10.0, 100.0, [f"Meets volume, but MOQ is {listing.min_order_quantity}"]
        return min(25.0, round(23.0 + tight_bonus, 1)), 100.0, [
            f"Fulfills 100% of {desired_quantity} {listing.product.unit} demand"
        ]

    fulfillment = round((listing.quantity / desired_quantity) * 100, 1)
    if fulfillment >= 50:
        pts = round(10.0 + 12.0 * (listing.quantity / desired_quantity), 1)
    else:
        pts = max(2.0, round(10.0 * (listing.quantity / desired_quantity), 1))
    return pts, fulfillment, [f"Partial lot: covers {fulfillment:.0f}% ({listing.quantity}/{desired_quantity})"]


def _score_location(listing: Listing, target_location: str = None):
    """Score geographical proximity or hub distance (max 15 pts)."""
    if not target_location or not target_location.strip():
        return 11.0, None, []

    buyer_loc = target_location.strip().lower()
    seller_loc = (listing.location or "").strip().lower()
    buyer_city = _extract_city(buyer_loc)
    seller_city = _extract_city(seller_loc)

    if buyer_city and seller_city and (buyer_city == seller_city or buyer_city in seller_loc or seller_city in buyer_loc):
        return 15.0, 0.0, [f"Same city hub ({listing.location})"]

    coord_b = CITY_COORDINATES.get(buyer_city)
    coord_s = CITY_COORDINATES.get(seller_city)
    if coord_b and coord_s:
        km = _haversine_km(coord_b[0], coord_b[1], coord_s[0], coord_s[1])
        if km <= 80:
            return 13.5, km, [f"Regional hub · {km:.0f} km away"]
        if km <= 250:
            return 11.0, km, [f"Nearby corridor · {km:.0f} km away"]
        if km <= 700:
            return 8.0, km, [f"Inter-state transit · {km:.0f} km"]
        return 4.5, km, [f"Long-haul freight · {km:.0f} km"]

    # Fallback state/token overlap
    b_tokens = _tokenize(buyer_loc)
    s_tokens = _tokenize(seller_loc)
    if b_tokens & s_tokens:
        return 10.5, None, [f"Same state/region ({listing.location})"]

    return 4.0, None, [f"Ships from {listing.location}"]


def _score_price(listing: Listing, max_price: float = None):
    """Score price competitiveness against buyer target or reference MRP (max 15 pts)."""
    reasons = []
    discount = listing.discount_percent

    if max_price and max_price > 0:
        if listing.expected_price <= max_price:
            headroom = (max_price - listing.expected_price) / max_price
            pts = round(min(15.0, 12.0 + 3.0 * min(1.0, headroom * 3)), 1)
            reasons.append(f"Within budget (₹{listing.expected_price:g} <= ₹{max_price:g})")
            return pts, reasons
        overage = (listing.expected_price - max_price) / max_price
        if overage <= 0.15:
            reasons.append(f"Negotiable ({overage * 100:.0f}% above target)")
            return round(9.0 - overage * 20, 1), reasons
        return max(1.0, round(5.0 - overage * 8, 1)), ["Above target price — send counter-offer"]

    # No target price specified: reward steeper surplus discounts below MRP
    if discount >= 30:
        reasons.append(f"{discount}% below reference MRP")
        return 14.5, reasons
    if discount >= 15:
        reasons.append(f"{discount}% below reference MRP")
        return 12.0, reasons
    if discount > 0:
        reasons.append(f"{discount}% below reference MRP")
        return 10.0, reasons
    return 8.5, []


def _score_condition_and_trust(listing: Listing, preferred_condition: str = None):
    """Score physical condition and business verification status (max 10 pts)."""
    reasons = []
    if preferred_condition and listing.condition == preferred_condition:
        cond_pts = 8.0
        reasons.append(f"Exact condition match: {listing.condition}")
    else:
        cond_pts = CONDITION_WEIGHTS.get(listing.condition, 5.5)

    trust_pts = 2.0 if (listing.business and listing.business.is_verified) else 0.5
    if listing.business and listing.business.is_verified:
        reasons.append("Verified business supplier")
    return min(10.0, round(cond_pts + trust_pts, 1)), reasons


def find_matching_listings(
    query: str = None,
    category_id: int = None,
    desired_quantity: int = None,
    location: str = None,
    max_price: float = None,
    condition: str = None,
    verified_only: bool = False,
    min_score: float = 0.0,
) -> list:
    """
    Smart Stock Matching Engine.

    Scores active surplus listings across 5 weighted dimensions (0-100) without external AI APIs:
    - Product name & category relevance (35 pts)
    - Quantity fulfillment fit (25 pts)
    - Location / proximity distance (15 pts)
    - Price competitiveness (15 pts)
    - Condition & supplier verification (10 pts)
    """
    listings = Listing.query.filter(Listing.status == "active", Listing.quantity > 0).all()

    results = []
    for lst in listings:
        if verified_only and not (lst.business and lst.business.is_verified):
            continue
        if condition and condition.strip() and lst.condition != condition.strip():
            # Keep strict condition filter when explicitly selected in search
            continue

        rel_pts, rel_reasons = _score_relevance(lst, query, category_id)
        # If user typed a specific query and there is zero text relevance (and no category match), skip noise
        if query and query.strip() and rel_pts <= (10.0 if category_id else 8.0):
            continue
        if category_id and lst.product and lst.product.category_id != category_id:
            continue

        qty_pts, fulfillment_pct, qty_reasons = _score_quantity(lst, desired_quantity)
        loc_pts, distance_km, loc_reasons = _score_location(lst, location)
        price_pts, price_reasons = _score_price(lst, max_price)
        cond_pts, cond_reasons = _score_condition_and_trust(lst, condition)

        total_score = round(min(100.0, rel_pts + qty_pts + loc_pts + price_pts + cond_pts), 1)
        if total_score < min_score:
            continue

        if total_score >= 82:
            grade = "Top Match"
        elif total_score >= 65:
            grade = "Strong Fit"
        else:
            grade = "Alternative Lot"

        all_reasons = (qty_reasons + loc_reasons + price_reasons + rel_reasons + cond_reasons)[:4]

        results.append(
            {
                "listing": lst,
                "total_score": total_score,
                "grade": grade,
                "fulfillment_pct": fulfillment_pct,
                "distance_km": distance_km,
                "savings_pct": lst.discount_percent,
                "breakdown": {
                    "relevance": rel_pts,
                    "quantity": qty_pts,
                    "location": loc_pts,
                    "price": price_pts,
                    "condition": cond_pts,
                },
                "reasons": all_reasons,
            }
        )

    results.sort(
        key=lambda r: (
            r["total_score"],
            1 if r["fulfillment_pct"] >= 100 else 0,
            -r["listing"].expected_price,
        ),
        reverse=True,
    )
    return results


def find_split_lot_suggestions(match_results: list, desired_quantity: int) -> dict | None:
    """
    When no single listing meets desired_quantity, combine up to 3 top-ranked partial lots
    so buyers can fulfill 100% of a bulk order across verified suppliers.
    """
    if not desired_quantity or desired_quantity <= 0 or not match_results:
        return None
    if any(item["listing"].quantity >= desired_quantity for item in match_results):
        return None

    selected = []
    accumulated_qty = 0
    total_cost = 0.0

    for item in match_results:
        lst = item["listing"]
        if lst.quantity <= 0:
            continue
        take = min(lst.quantity, desired_quantity - accumulated_qty)
        if take <= 0:
            break
        selected.append(
            {
                "listing": lst,
                "take_quantity": take,
                "subtotal": round(take * lst.expected_price, 2),
                "score": item["total_score"],
            }
        )
        accumulated_qty += take
        total_cost += take * lst.expected_price
        if accumulated_qty >= desired_quantity or len(selected) >= 3:
            break

    if len(selected) < 2:
        return None

    return {
        "lots": selected,
        "covered_quantity": accumulated_qty,
        "requested_quantity": desired_quantity,
        "coverage_pct": round((accumulated_qty / desired_quantity) * 100, 1),
        "estimated_total": round(total_cost, 2),
        "blended_unit_price": round(total_cost / accumulated_qty, 2) if accumulated_qty else 0,
    }
