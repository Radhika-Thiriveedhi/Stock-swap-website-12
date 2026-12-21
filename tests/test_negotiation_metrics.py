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
