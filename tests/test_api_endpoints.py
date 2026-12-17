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

def test_listings_api_filter_no_matches_returns_zero(client, buyer_user):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    res = client.get('/listings/api/filter?q=NoSuchItem999')
    assert res.status_code == 200 and res.get_json()['count'] == 0

def test_exchange_summary_api_rejects_unrelated_buyer(client, sample_listing, buyer_user, second_buyer):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    client.post(f'/exchanges/create/{sample_listing.id}', data={'requested_quantity': '10', 'offered_price': '25'})
    from models.exchange_request import ExchangeRequest

    eid = ExchangeRequest.query.first().id
    client.get('/auth/logout')
    login_as(client, 'buyer2@metro.in', 'Buyer@123')
    assert client.get(f'/exchanges/api/{eid}/summary').status_code == 403

def test_notifications_api_summary_reports_unread_counts(client, seller_user):
    from services.notification_service import create_notification

    create_notification(seller_user.id, 'Alert', 'Stock threshold test', commit=True)
    login_as(client, 'seller@abc.in', 'Seller@123')
    res = client.get('/notifications/api/summary')
    assert res.status_code == 200 and res.get_json()['unread'] >= 1

def test_reports_csv_export_endpoints_succeed_for_seller(client, sample_listing, seller_user):
    login_as(client, 'seller@abc.in', 'Seller@123')
    inv_csv = client.get('/reports/export/inventory')
    assert inv_csv.status_code == 200
    txn_csv = client.get('/reports/export/transactions')
    assert txn_csv.status_code == 200

def test_mark_all_notifications_read_ajax_returns_count(client, buyer_user):
    from services.notification_service import create_notification

    create_notification(buyer_user.id, 'Note', 'Unread test', commit=True)
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    res = client.post('/notifications/mark-all-read', headers={'X-Requested-With': 'XMLHttpRequest'})
    assert res.status_code == 200 and res.get_json()['marked'] >= 1
