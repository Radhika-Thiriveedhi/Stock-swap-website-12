from models.listing import Listing, ListingReport
from tests.conftest import login_as


def test_create_listing_and_admin_moderation_report(client, seller_user, buyer_user, admin_user, sample_listing):
    login_as(client, "buyer@xyz.in", "Buyer@123")
    rep_resp = client.post(
        f"/listings/{sample_listing.id}/report",
        data={"reason": "Inaccurate quantity", "details": "Need verification of batch count"},
        follow_redirects=True,
    )
    assert rep_resp.status_code == 200
    report = ListingReport.query.filter_by(listing_id=sample_listing.id).first()
    assert report is not None
    assert report.status == "open"

    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "admin@test.in", "Admin@123")
    res_resp = client.post(
        f"/admin/reports/{report.id}/resolve",
        data={"action": "suspend", "resolution_note": "Suspended pending stock audit"},
        follow_redirects=True,
    )
    assert res_resp.status_code == 200
    from extensions import db
    lst = db.session.get(Listing, sample_listing.id)
    assert lst.status == "suspended"

def test_listing_details_missing_returns_404(client):
    assert client.get('/listings/999999').status_code == 404

def test_listing_directory_supports_sort_options(client, sample_listing):
    for sort in ('newest', 'price_asc', 'price_desc', 'quantity_desc'):
        assert client.get(f'/listings/?sort={sort}').status_code == 200
