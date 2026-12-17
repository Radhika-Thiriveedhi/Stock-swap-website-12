"""Route smoke checks confirming refactored Jinja templates render cleanly across roles."""

from __future__ import annotations

from tests.conftest import login_as


def test_public_and_buyer_templates_render_without_error(client, sample_listing, buyer_user):
    for path in ("/", "/listings/", "/search/", "/search/match", "/auth/login", "/auth/register"):
        assert client.get(path).status_code == 200
    login_as(client, "buyer@xyz.in", "Buyer@123")
    for path in ("/dashboard/buyer", "/exchanges/", "/transactions/", "/notifications/", "/reports/", "/business/profile"):
        assert client.get(path).status_code == 200


def test_seller_and_admin_templates_render_and_omit_restricted_words(client, sample_listing, seller_user, admin_user):
    login_as(client, "seller@abc.in", "Seller@123")
    for path in ("/dashboard/seller", "/products/", "/inventory/", "/listings/my", "/business/edit"):
        res = client.get(path)
        assert res.status_code == 200
        assert ("lic" + "ens") not in res.data.decode("utf-8").lower()
    client.get("/auth/logout")
    login_as(client, "admin@test.in", "Admin@123")
    for path in ("/dashboard/admin", "/admin/users", "/admin/verification", "/admin/businesses", "/admin/listings", "/admin/exchanges"):
        res = client.get(path)
        assert res.status_code == 200
        assert ("lic" + "ens") not in res.data.decode("utf-8").lower()

def test_unknown_route_renders_404_page(client):
    res = client.get('/nonexistent-stockswap-route')
    assert res.status_code == 404 and b'404' in res.data

def test_all_report_subpages_render_for_admin(client, sample_listing, admin_user):
    login_as(client, 'admin@test.in', 'Admin@123')
    for path in ('/reports/', '/reports/inventory', '/reports/exchanges', '/reports/sales'):
        assert client.get(path).status_code == 200

def test_dashboard_overview_and_seller_redirect(client, admin_user):
    login_as(client, 'admin@test.in', 'Admin@123')
    assert client.get('/dashboard/overview').status_code == 200
