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
