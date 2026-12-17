from extensions import db
from models.business import Business
from models.category import Category
from models.inventory import Inventory
from models.listing import Listing
from models.product import Product
from models.user import User
from services.stock_matching import find_matching_listings, find_split_lot_suggestions
from tests.conftest import login_as


def test_smart_stock_matching_ranks_best_fit_first(app, seller_user, sample_listing):
    # Add a second seller farther away with higher price and smaller partial quantity
    u2 = User(name="Delhi Seller", email="delhi@supply.in", role="seller")
    u2.set_password("Seller@123")
    db.session.add(u2)
    db.session.flush()
    b2 = Business(
        owner_id=u2.id,
        business_name="North Paper Mart",
        business_type="Distributor",
        location="Delhi, NCR",
        verification_status="pending",
    )
    db.session.add(b2)
    db.session.flush()

    cat = Category.query.filter_by(slug="stationery-office").first()
    p2 = Product(
        business_id=b2.id,
        product_name="Spiral Notebooks",
        sku="NB-DEL",
        category_id=cat.id,
        unit="notebooks",
    )
    db.session.add(p2)
    db.session.flush()
    inv2 = Inventory(business_id=b2.id, product_id=p2.id, total_quantity=40, available_quantity=40)
    db.session.add(inv2)
    db.session.flush()
    lst2 = Listing(
        listing_code="LST-DEL40",
        inventory_id=inv2.id,
        quantity=40,
        initial_quantity=40,
        min_order_quantity=5,
        expected_price=30.0,
        condition="Open Box",
        location="Delhi, NCR",
        status="active",
    )
    db.session.add(lst2)
    db.session.commit()

    matches = find_matching_listings(
        query="Notebooks",
        desired_quantity=70,
        location="Pune",
        max_price=28.0,
    )
    assert len(matches) == 2
    assert matches[0]["listing"].id == sample_listing.id
    assert matches[0]["fulfillment_pct"] == 100.0
    assert matches[0]["total_score"] > matches[1]["total_score"]

    # Demand exceeding single lot (120 units) triggers combined split-lot plan
    split = find_split_lot_suggestions(matches, desired_quantity=120)
    assert split is not None
    assert len(split["lots"]) == 2
    assert split["covered_quantity"] == 120


def test_search_routes_api_and_seeded_pages_render_cleanly(client, seller_user, buyer_user, admin_user, sample_listing):
    # Public routes
    for path in ["/", "/listings/", "/search/", "/search/results?q=Notebooks", "/search/match?q=Notebooks&quantity=70&location=Pune", "/health"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Failed GET {path}"

    api_resp = client.get("/search/api/match?q=Notebooks&quantity=70&location=Pune")
    assert api_resp.status_code == 200
    data = api_resp.get_json()
    assert data["count"] >= 1
    assert data["matches"][0]["total_score"] > 70

    # Seller routes
    login_as(client, "seller@abc.in", "Seller@123")
    for path in [
        "/dashboard/seller",
        "/dashboard/overview",
        "/business/profile",
        "/business/edit",
        "/products/",
        "/inventory/",
        "/listings/my",
        "/exchanges/incoming",
        "/transactions/",
        "/notifications/",
        "/reports/",
        "/reports/inventory",
        "/reports/exchanges",
        "/reports/sales",
        "/reports/export/transactions",
    ]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Seller GET {path} failed"

    # Buyer routes
    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "buyer@xyz.in", "Buyer@123")
    for path in ["/dashboard/buyer", "/exchanges/outgoing", "/exchanges/", "/transactions/", "/reports/", "/business/profile"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Buyer GET {path} failed"

    # Admin routes
    client.get("/auth/logout", follow_redirects=True)
    login_as(client, "admin@test.in", "Admin@123")
    for path in [
        "/dashboard/admin",
        "/admin/users",
        "/admin/businesses",
        "/admin/verification",
        "/admin/listings",
        "/admin/exchanges",
    ]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Admin GET {path} failed"

    # 404 page
    assert client.get("/nonexistent-lot-page").status_code == 404


def test_search_api_match_returns_json_payload(client, sample_listing):
    res = client.get('/search/api/match?q=Notebooks&quantity=20')
    assert res.status_code == 200
    assert isinstance(res.get_json(), (dict, list))

def test_search_results_page_accepts_condition_and_price(client, sample_listing):
    res = client.get('/search/results?q=Notebooks&max_price=50')
    assert res.status_code == 200 and b'Notebooks' in res.data
