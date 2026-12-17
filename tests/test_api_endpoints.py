"""Integration tests for StockSwap JSON summary, filter, and notification endpoints."""

from __future__ import annotations

from tests.conftest import login_as


def test_workspace_summary_and_listing_filter_json(client, sample_listing, buyer_user):
    assert client.get("/api/workspace/summary").status_code == 302
    login_as(client, "buyer@xyz.in", "Buyer@123")
    ws = client.get("/api/workspace/summary")
    assert ws.status_code == 200
    assert ws.get_json()["active_listings"] >= 1
    fl = client.get("/listings/api/filter?q=Notebooks")
    assert fl.status_code == 200
    assert fl.get_json()["count"] >= 1
