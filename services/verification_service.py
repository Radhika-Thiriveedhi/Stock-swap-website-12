from extensions import db
from models import utc_now
from models.business import Business
from services.notification_service import create_notification
from utils.helpers import log_activity


def verify_business(
    business: Business,
    admin_user,
    status: str,
    notes: str = None,
) -> Business:
    """Approve, reject, or reset verification status for a business profile."""
    if status not in ("verified", "rejected", "pending"):
        raise ValueError("Invalid verification status.")

    business.verification_status = status
    business.verification_notes = notes.strip() if notes else None
    business.verified_by = admin_user.id
    business.verified_at = utc_now() if status == "verified" else None

    title = (
        "Business Profile Verified"
        if status == "verified"
        else ("Verification Requires Attention" if status == "rejected" else "Verification Reset")
    )
    msg = (
        f"Congratulations! {business.business_name} is now verified on StockSwap."
        if status == "verified"
        else f"Verification status for {business.business_name} changed to '{status}'."
        + (f" Reason: {notes}" if notes else "")
    )
    create_notification(
        user_id=business.owner_id,
        title=title,
        message=msg,
        category="verification",
        link_url="/business/profile",
    )
    log_activity(
        admin_user.id,
        f"Updated business verification to {status}",
        entity_type="business",
        entity_id=business.id,
        details=f"{business.business_name}: {notes or status}",
    )
    db.session.commit()
    return business



def count_verified_businesses() -> int:
    """Return current count of admin-verified active B2B hubs."""
    return Business.query.filter_by(verification_status="verified").count()



def summarize_verified_hubs_by_type(businesses: list) -> dict:
    """Group admin-verified trade hubs by business_type and unique city location."""
    by_type: dict[str, int] = {}
    cities: set[str] = set()
    for b in businesses:
        if getattr(b, "verification_status", "") == "verified":
            btype = getattr(b, "business_type", None) or "Other"
            by_type[btype] = by_type.get(btype, 0) + 1
            loc = (getattr(b, "location", "") or "").strip()
            if loc:
                cities.add(loc)
    return {"verified_count": sum(by_type.values()), "by_type": by_type, "cities": sorted(cities)}



def is_business_verified_ready(business) -> bool:
    """Return True when a non-null Business entity holds verified status."""
    return bool(business is not None and getattr(business, "verification_status", "") == "verified")
