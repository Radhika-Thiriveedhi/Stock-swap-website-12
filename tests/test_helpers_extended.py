"""Unit tests for numeric clamps, truncation, percentages, and discounts."""

from __future__ import annotations

from services.listing_service import compute_discount_percent
from services.report_service import classify_fulfillment_tier
from utils.helpers import clamp_int, safe_percentage, truncate_text


def test_clamp_int_and_truncate_text():
    assert clamp_int("250", 1, 100, 10) == 100
    assert clamp_int("bad", 1, 100, 10) == 10
    assert clamp_int("-5", 1, 100, 10) == 1
    assert truncate_text("Alpha   Beta   Gamma", limit=12) == "Alpha Bet..."


def test_safe_percentage_and_fulfillment_tiers():
    assert safe_percentage(1, 0) == 0.0
    assert safe_percentage(50, 200) == 25.0
    assert compute_discount_percent(75, 100) == 25.0
    assert compute_discount_percent(120, 100) == 0.0
    assert classify_fulfillment_tier(80, 100) == "High Velocity"
    assert classify_fulfillment_tier(40, 100) == "Steady"
    assert classify_fulfillment_tier(10, 100) == "Early Stage"
