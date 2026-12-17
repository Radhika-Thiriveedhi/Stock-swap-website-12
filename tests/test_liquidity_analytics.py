"""Tests for listing liquidity metrics, marketplace rollups, APIs, and bounds."""

from __future__ import annotations

from types import SimpleNamespace

from services.listing_service import compute_listing_liquidity, is_bulk_ready_listing
from services.report_service import clamp_pagination_limit, summarize_marketplace_liquidity
from tests.conftest import login_as
from utils.validators import is_valid_phone_number, is_valid_price_range


def test_compute_listing_liquidity_and_bulk_threshold():
    lot = SimpleNamespace(id=1, initial_quantity=100, quantity=40, expected_price=30.0, status="active")
    liq = compute_listing_liquidity(lot)
    assert liq["remaining_percent"] == 40.0
    assert liq["lot_value"] == 1200.0
    assert is_bulk_ready_listing(lot, min_lot_value=1000.0) is True
    assert is_bulk_ready_listing(lot, min_lot_value=2000.0) is False



def test_summarize_marketplace_liquidity_counts_verified_and_units():
    lots = [
        SimpleNamespace(status="active", quantity=50, expected_price=10.0, business=SimpleNamespace(is_verified=True)),
        SimpleNamespace(status="active", quantity=20, expected_price=5.0, business=SimpleNamespace(is_verified=False)),
        SimpleNamespace(status="sold_out", quantity=0, expected_price=10.0, business=SimpleNamespace(is_verified=True)),
    ]
    res = summarize_marketplace_liquidity(lots)
    assert res["active_lot_count"] == 2
    assert res["verified_lot_count"] == 1
    assert res["total_available_units"] == 70
    assert res["total_open_value"] == 600.0



def test_liquidity_api_endpoints_authenticated(client, sample_listing, buyer_user):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    lot_res = client.get(f"/listings/api/{sample_listing.id}/liquidity")
    assert lot_res.status_code == 200
    assert lot_res.get_json()["remaining_quantity"] == 100
    sum_res = client.get("/reports/api/liquidity-summary")
    assert sum_res.status_code == 200 and sum_res.get_json()["active_lot_count"] >= 1



def test_liquidity_apis_require_auth_and_return_404(client, buyer_user):
    assert client.get("/listings/api/1/liquidity").status_code == 302
    assert client.get("/reports/api/liquidity-summary").status_code == 302
    login_as(client, "buyer@xyz.in", "Buyer@123")
    assert client.get("/listings/api/999999/liquidity").status_code == 404



def test_phone_and_price_range_validator_edges():
    assert is_valid_phone_number("+91 98220-01122") is True
    assert is_valid_phone_number("123") is False
    assert is_valid_phone_number(None) is False
    assert is_valid_price_range(10, 50) is True
    assert is_valid_price_range(100, 20) is False
    assert is_valid_price_range("abc", 20) is False



def test_clamp_pagination_limit_boundaries():
    assert clamp_pagination_limit("500", minimum=1, maximum=100, default=20) == 100
    assert clamp_pagination_limit("0", minimum=1, maximum=100, default=20) == 1
    assert clamp_pagination_limit("bad", minimum=1, maximum=100, default=20) == 20



def test_inactive_listing_not_marked_bulk_ready():
    lot = SimpleNamespace(id=2, initial_quantity=50, quantity=50, expected_price=100.0, status="paused")
    assert is_bulk_ready_listing(lot, min_lot_value=10.0) is False
