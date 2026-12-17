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
