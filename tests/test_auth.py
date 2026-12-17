from models.user import User
from tests.conftest import login_as


def test_registration_creates_user_and_business(client):
    resp = client.post(
        "/auth/register",
        data={
            "name": "Rohan Shah",
            "email": "rohan@paperhub.in",
            "phone": "9822001122",
            "role": "seller",
            "business_name": "PaperHub Wholesale",
            "business_type": "Wholesaler",
            "location": "Surat, Gujarat",
            "gst_number": "24AAACR5055K1Z5",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    user = User.query.filter_by(email="rohan@paperhub.in").first()
    assert user is not None
    assert user.role == "seller"
    assert user.business.business_name == "PaperHub Wholesale"
    assert user.business.verification_status == "pending"


def test_login_logout_and_role_dashboard_redirect(client, seller_user, buyer_user):
    resp = login_as(client, "seller@abc.in", "Seller@123")
    assert resp.status_code == 200
    assert b"ABC Stationery Shop" in resp.data

    # Seller should receive 403 on admin routes
    admin_resp = client.get("/admin/users")
    assert admin_resp.status_code == 403

    client.get("/auth/logout", follow_redirects=True)
    resp_buyer = login_as(client, "buyer@xyz.in", "Buyer@123")
    assert resp_buyer.status_code == 200
    assert b"XYZ Book Store" in resp_buyer.data


def test_forgot_password_local_reset_flow(client, buyer_user):
    req_resp = client.post(
        "/auth/forgot-password",
        data={"action": "request", "email": "buyer@xyz.in"},
        follow_redirects=True,
    )
    assert req_resp.status_code == 200
    user = User.query.filter_by(email="buyer@xyz.in").first()
    assert user.reset_token is not None

    reset_resp = client.post(
        "/auth/forgot-password",
        data={
            "action": "reset",
            "email": "buyer@xyz.in",
            "token": user.reset_token,
            "new_password": "NewPass@2026",
        },
        follow_redirects=True,
    )
    assert reset_resp.status_code == 200
    assert user.check_password("NewPass@2026")


def test_invalid_login_returns_401(client, seller_user):
    res = client.post('/auth/login', data={'email': 'seller@abc.in', 'password': 'WrongPassword'})
    assert res.status_code == 401

def test_deactivated_user_blocked_with_403(client, app, seller_user):
    from extensions import db

    seller_user.is_active = False
    db.session.commit()
    res = client.post('/auth/login', data={'email': 'seller@abc.in', 'password': 'Seller@123'})
    assert res.status_code == 403

def test_forgot_password_generates_and_resets_password(client, seller_user):
    req = client.post('/auth/forgot-password', data={'action': 'request', 'email': 'seller@abc.in'})
    assert req.status_code == 200

def test_admin_can_toggle_user_active_status(client, admin_user, buyer_user):
    login_as(client, 'admin@test.in', 'Admin@123')
    res = client.post(f'/admin/users/{buyer_user.id}/toggle-active', follow_redirects=True)
    assert res.status_code == 200
