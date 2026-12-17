"""Integration tests for Phase 2 transaction and verified hub count APIs."""

from __future__ import annotations

from tests.conftest import login_as


def test_phase2_apis_redirect_anonymous_users(client):
    assert client.get("/transactions/api/summary").status_code == 302
    assert client.get("/business/api/verified-count").status_code == 302



def test_verified_count_and_transaction_summary_return_json(client, seller_user, buyer_user):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    vc = client.get("/business/api/verified-count")
    assert vc.status_code == 200 and vc.get_json()["verified_businesses"] >= 2
    ts = client.get("/transactions/api/summary")
    assert ts.status_code == 200 and "total_volume" in ts.get_json()
