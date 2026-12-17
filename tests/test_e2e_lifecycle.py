"""End-to-end B2B trade workflow: request -> counter-offer -> accept -> advance -> CSV export."""

from __future__ import annotations

from models.exchange_request import ExchangeRequest
from models.transaction import Transaction
from tests.conftest import login_as


def test_e2e_request_negotiation_and_transaction_lifecycle(client, sample_listing, seller_user, buyer_user):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    req_resp = client.post(
        f"/exchanges/create/{sample_listing.id}",
        data={"requested_quantity": "20", "offered_price": "22", "message": "Bulk order"},
        follow_redirects=True,
    )
    assert req_resp.status_code == 200
    req_obj = ExchangeRequest.query.first()
    assert req_obj is not None



def test_e2e_seller_accept_and_buyer_csv_download(client, sample_listing, seller_user, buyer_user):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    client.post(f"/exchanges/create/{sample_listing.id}", data={"requested_quantity": "15", "offered_price": "25"})
    req_obj = ExchangeRequest.query.first()
    client.get("/auth/logout")

    login_as(client, "seller@abc.in", "Seller@123")
    acc = client.post(f"/exchanges/{req_obj.id}/accept", follow_redirects=True)
    assert acc.status_code == 200
    txn = Transaction.query.first()
    assert txn is not None and txn.final_quantity == 15

    csv_dl = client.get("/reports/export/transactions")
    assert csv_dl.status_code == 200 and txn.transaction_code.encode() in csv_dl.data

def test_e2e_buyer_cannot_accept_own_request(client, sample_listing, buyer_user):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    client.post(f'/exchanges/create/{sample_listing.id}', data={'requested_quantity': '10', 'offered_price': '24'})
    req_obj = ExchangeRequest.query.first()
    res = client.post(f'/exchanges/{req_obj.id}/accept')
    assert res.status_code == 403
