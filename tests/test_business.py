from models.business import Business
from tests.conftest import login_as


def test_business_profile_update_and_admin_verification(client, seller_user, admin_user):
    seller_user.business.verification_status = "pending"
    from extensions import db
    db.session.commit()

    login_as(client, "seller@abc.in", "Seller@123")
    resp = client.post(
        "/business/edit",
        data={
            "business_name": "ABC Stationery Shop Pvt Ltd",
            "business_type": "Wholesaler",
            "location": "Pune, Maharashtra",
            "description": "Updated surplus distributor bio.",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"ABC Stationery Shop Pvt Ltd" in resp.data

    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "admin@test.in", "Admin@123")
    verify_resp = client.post(
        f"/admin/businesses/{seller_user.business.id}/verify",
        data={"status": "verified", "notes": "GSTIN verified"},
        follow_redirects=True,
    )
    assert verify_resp.status_code == 200
    refreshed = db.session.get(Business, seller_user.business.id)
    assert refreshed.verification_status == "verified"
    assert refreshed.is_verified is True

def test_business_profile_requires_login(client):
    assert client.get('/business/profile').status_code == 302

def test_business_details_missing_id_returns_404(client, buyer_user):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/business/999999').status_code == 404

def test_non_admin_denied_business_verification_queue(client, buyer_user):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/admin/verification').status_code == 403
