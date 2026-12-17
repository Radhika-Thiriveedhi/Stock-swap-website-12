from models.exchange_request import ExchangeRequest
from tests.conftest import login_as


def test_buyer_can_submit_exchange_request_and_seller_can_accept(client, seller_user, buyer_user, sample_listing):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    resp = client.post(
        f"/exchanges/create/{sample_listing.id}",
        data={
            "requested_quantity": "40",
            "offered_price": "26",
            "delivery_preference": "Buyer Pickup",
            "message": "Taking 40 notebooks at asking price",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    req = ExchangeRequest.query.filter_by(listing_id=sample_listing.id).first()
    assert req is not None
    assert req.status == "pending"

    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "seller@abc.in", "Seller@123")
    acc_resp = client.post(f"/exchanges/{req.id}/accept", follow_redirects=True)
    assert acc_resp.status_code == 200

    from extensions import db
    db.session.refresh(req)
    db.session.refresh(sample_listing)
    assert req.status == "confirmed"
    assert sample_listing.quantity == 60
    assert sample_listing.inventory.reserved_quantity == 40
    assert sample_listing.inventory.available_quantity == 60

def test_transaction_list_redirects_anonymous_client(client):
    assert client.get('/transactions/').status_code == 302

def test_exchange_details_missing_id_returns_404(client, buyer_user):
    from tests.conftest import login_as

    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/exchanges/999999').status_code == 404
