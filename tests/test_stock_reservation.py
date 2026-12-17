from datetime import timedelta

import pytest

from extensions import db
from models import utc_now
from services.exchange_service import accept_request_directly, cancel_request, create_exchange_request
from services.stock_reservation import release_expired_reservations
from services.transaction_service import advance_transaction_status


def test_prevents_double_reservation_and_releases_on_cancel_and_expiry(
    app, seller_user, buyer_user, second_buyer, sample_listing
):
    # Buyer 1 requests 70 units; Buyer 2 requests 60 units while 100 are available
    req1 = create_exchange_request(sample_listing, buyer_user, requested_quantity=70, offered_price=24.0)
    req2 = create_exchange_request(sample_listing, second_buyer, requested_quantity=60, offered_price=25.0)

    # Seller accepts Buyer 1 -> 70 reserved, 30 remaining
    accept_request_directly(req1, seller_user)
    db.session.refresh(sample_listing)
    assert sample_listing.quantity == 30
    assert sample_listing.inventory.available_quantity == 30
    assert sample_listing.inventory.reserved_quantity == 70

    # Seller trying to accept Buyer 2's 60 units must fail cleanly (only 30 available)
    with pytest.raises(ValueError):
        accept_request_directly(req2, seller_user)
    db.session.rollback()

    # Cancelling Buyer 1 restores all 70 units back to available stock & listing
    cancel_request(req1, buyer_user, reason="Buyer schedule shifted")
    db.session.refresh(sample_listing)
    assert sample_listing.quantity == 100
    assert sample_listing.inventory.available_quantity == 100
    assert sample_listing.inventory.reserved_quantity == 0

    # Now Buyer 2 can confirm 60 units; if reservation expires, release restores 60 units
    accept_request_directly(req2, seller_user)
    db.session.refresh(sample_listing)
    assert sample_listing.inventory.reserved_quantity == 60
    assert sample_listing.inventory.available_quantity == 40

    req2.expires_at = utc_now() - timedelta(hours=1)
    db.session.commit()
    released = release_expired_reservations()
    assert released == 1

    db.session.refresh(sample_listing)
    db.session.refresh(req2)
    assert req2.status == "expired"
    assert sample_listing.inventory.available_quantity == 100
    assert sample_listing.inventory.reserved_quantity == 0

    # Complete lifecycle test: reserve 30 and mark completed -> completed_quantity becomes 30
    req3 = create_exchange_request(sample_listing, buyer_user, requested_quantity=30, offered_price=26.0)
    accept_request_directly(req3, seller_user)
    advance_transaction_status(req3.transaction, "completed", buyer_user)
    db.session.refresh(sample_listing)
    assert sample_listing.inventory.reserved_quantity == 0
    assert sample_listing.inventory.completed_quantity == 30
    assert sample_listing.inventory.available_quantity == 70

def test_release_expired_reservations_returns_zero_when_clean(app):
    from services.stock_reservation import release_expired_reservations

    assert release_expired_reservations() == 0
