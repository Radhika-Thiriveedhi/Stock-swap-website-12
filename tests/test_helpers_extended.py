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

def test_validators_reject_zero_and_negative_inputs():
    from utils.validators import parse_optional_date, parse_positive_float, parse_positive_int

    assert parse_positive_int(0)[0] is None
    assert parse_positive_float(-1.5)[0] is None
    assert parse_optional_date('2026-99-99')[0] is None
    assert parse_optional_date('')[0] is None

def test_gst_and_email_validation_rules():
    from utils.validators import is_valid_email, is_valid_gst

    assert is_valid_email('trade@abc.in') is True
    assert is_valid_email('bad-email') is False
    assert is_valid_gst('27AABCA4512R1Z8') is True
    assert is_valid_gst('X') is False

def test_config_auditor_flags_dev_secret_outside_testing():
    from config import audit_environment_config

    assert len(audit_environment_config({'TESTING': False, 'SECRET_KEY': 'dev'})) >= 1
    assert audit_environment_config({'TESTING': True, 'SECRET_KEY': 'dev'}) == []

def test_clamp_int_handles_none_with_default():
    assert clamp_int(None, 5, 20, 12) == 12

def test_truncate_text_short_limit_returns_cleaned():
    assert truncate_text('hello  world', limit=2) == 'hello world'

def test_format_currency_handles_none_and_decimals():
    from utils.helpers import format_currency

    assert format_currency(None) == '₹0'
    assert format_currency(12.5) == '₹12.50'

def test_slugify_normalizes_symbols_and_spaces():
    from utils.helpers import slugify

    assert slugify('Paper & Office Supplies!') == 'paper-office-supplies'
