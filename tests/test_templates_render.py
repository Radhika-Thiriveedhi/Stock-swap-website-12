"""Route smoke checks confirming refactored Jinja templates render cleanly across roles."""

from __future__ import annotations

from tests.conftest import login_as


def test_public_and_buyer_templates_render_without_error(client, sample_listing, buyer_user):
    for path in ("/", "/listings/", "/search/", "/search/match", "/auth/login", "/auth/register"):
        assert client.get(path).status_code == 200
    login_as(client, "buyer@xyz.in", "Buyer@123")
    for path in ("/dashboard/buyer", "/exchanges/", "/transactions/", "/notifications/", "/reports/", "/business/profile"):
        assert client.get(path).status_code == 200
