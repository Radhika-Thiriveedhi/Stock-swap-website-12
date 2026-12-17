"""Integration tests for Phase 2 transaction and verified hub count APIs."""

from __future__ import annotations

from tests.conftest import login_as


def test_phase2_apis_redirect_anonymous_users(client):
    assert client.get("/transactions/api/summary").status_code == 302
    assert client.get("/business/api/verified-count").status_code == 302
