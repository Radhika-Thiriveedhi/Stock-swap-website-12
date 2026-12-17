from extensions import db
from models.exchange_request import ExchangeRequest
from tests.conftest import login_as


def test_abc_xyz_full_negotiation_workflow(client, seller_user, buyer_user, sample_listing):
    """
    Reproduce the exact StockSwap reference scenario:
    - Seller ABC Stationery Shop has 100 notebooks
    - Buyer XYZ Book Store requests 70 notebooks at ₹25/unit
    - Seller proposes ₹23/unit
    - Buyer accepts -> 70 reserved, 30 remaining, ₹1,610 total agreed value, Confirmed
    """
    login_as(client, "buyer@xyz.in", "Buyer@123")
    client.post(
        f"/exchanges/create/{sample_listing.id}",
        data={
            "requested_quantity": "70",
            "offered_price": "25",
            "delivery_preference": "Buyer Pickup",
            "message": "Requesting 70 notebooks at ₹25 per unit.",
        },
        follow_redirects=True,
    )
    req = ExchangeRequest.query.filter_by(listing_id=sample_listing.id).first()
    assert req.requested_quantity == 70
    assert req.offered_price == 25.0

    # Seller counter-offers ₹23 per unit
    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "seller@abc.in", "Seller@123")
    counter_resp = client.post(
        f"/negotiations/{req.id}/send-offer",
        data={
            "offered_price": "23",
            "proposed_quantity": "70",
            "message": "Accepted quantity; proposing ₹23 per unit.",
        },
        follow_redirects=True,
    )
    assert counter_resp.status_code == 200
    db.session.refresh(req)
    assert req.status == "negotiating"
    seller_offer = req.latest_offer
    assert seller_offer.offered_price == 23.0

    # Buyer accepts ₹23/unit offer
    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "buyer@xyz.in", "Buyer@123")
    accept_resp = client.post(f"/negotiations/offer/{seller_offer.id}/accept", follow_redirects=True)
    assert accept_resp.status_code == 200

    db.session.refresh(req)
    db.session.refresh(sample_listing)
    assert req.status == "confirmed"
    assert req.agreed_price == 23.0
    assert req.transaction.total_amount == 1610.0
    assert sample_listing.quantity == 30
    assert sample_listing.inventory.available_quantity == 30
    assert sample_listing.inventory.reserved_quantity == 70

    # Verify negotiation history, confirmation slip, and transaction details render cleanly
    slip_resp = client.get(f"/transactions/{req.transaction.id}/confirmation")
    assert slip_resp.status_code == 200
    assert b"1,610" in slip_resp.data
    assert b"30 notebooks" in slip_resp.data
    assert client.get(f"/negotiations/{req.id}").status_code == 200
    assert client.get(f"/negotiations/{req.id}/history").status_code == 200
    assert client.get(f"/transactions/{req.transaction.id}").status_code == 200


def test_seed_demo_data_populates_reference_workflow(app):
    from seed_data import seed_demo_data
    from models.transaction import Transaction

    assert seed_demo_data() is True
    assert seed_demo_data() is False  # Idempotent on second call
    txn = Transaction.query.filter_by(transaction_code="TXN-2026-1610").first()
    assert txn is not None
    assert txn.final_quantity == 70
    assert txn.final_price == 23.0
    assert txn.total_amount == 1610.0
    assert txn.listing.quantity == 30


def test_negotiation_room_missing_id_returns_404(client, buyer_user):
    from tests.conftest import login_as

    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/negotiations/999999').status_code == 404
