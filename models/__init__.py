from datetime import datetime, timezone


def utc_now():
    """Return current UTC timestamp as naive datetime for SQLite consistency."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


from models.user import User  # noqa: E402
from models.business import Business  # noqa: E402
from models.category import Category  # noqa: E402
from models.product import Product  # noqa: E402
from models.inventory import Inventory, InventoryMovement  # noqa: E402
from models.listing import Listing, ListingReport  # noqa: E402
from models.exchange_request import ExchangeRequest  # noqa: E402
from models.negotiation import Negotiation  # noqa: E402
from models.transaction import Transaction  # noqa: E402
from models.notification import Notification  # noqa: E402
from models.activity_log import ActivityLog  # noqa: E402

__all__ = [
    "utc_now",
    "User",
    "Business",
    "Category",
    "Product",
    "Inventory",
    "InventoryMovement",
    "Listing",
    "ListingReport",
    "ExchangeRequest",
    "Negotiation",
    "Transaction",
    "Notification",
    "ActivityLog",
]
