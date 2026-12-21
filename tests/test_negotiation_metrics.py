"""Unit, API, and RBAC tests for negotiation telemetry and verified hub analytics."""

from __future__ import annotations

from types import SimpleNamespace

from models.exchange_request import ExchangeRequest
from services.negotiation_service import has_active_counter_offer, summarize_negotiation_history
from services.verification_service import is_business_verified_ready, summarize_verified_hubs_by_type
from tests.conftest import login_as
from utils.helpers import format_lot_count_label


def test_summarize_negotiation_history_and_active_flag():
    offers = [
        SimpleNamespace(offered_price=24.0, status="countered"),
        SimpleNamespace(offered_price=26.5, status="pending"),
    ]
    res = summarize_negotiation_history(offers)
    assert res == {"total_offers": 2, "pending_offers": 1, "min_offered_price": 24.0, "max_offered_price": 26.5}
    assert has_active_counter_offer(offers) is True
    assert has_active_counter_offer([]) is False



def test_verified_hubs_summary_and_lot_label_formatting():
    hubs = [
        SimpleNamespace(verification_status="verified", business_type="Wholesaler", location="Pune"),
        SimpleNamespace(verification_status="verified", business_type="Retailer", location="Mumbai"),
        SimpleNamespace(verification_status="pending", business_type="Wholesaler", location="Delhi"),
    ]
    res = summarize_verified_hubs_by_type(hubs)
    assert res["verified_count"] == 2 and res["cities"] == ["Mumbai", "Pune"]
    assert is_business_verified_ready(hubs[0]) is True
    assert is_business_verified_ready(hubs[2]) is False
    assert format_lot_count_label(1) == "1 lot"
    assert format_lot_count_label("bad") == "0 lots"
