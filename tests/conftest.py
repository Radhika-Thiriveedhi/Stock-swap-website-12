import pytest

from app import create_app
from extensions import db
from models.business import Business
from models.inventory import Inventory
from models.listing import Listing
from models.product import Product
from models.user import User
from seed_data import seed_categories


@pytest.fixture()
def app():
    test_app = create_app("testing")
    with test_app.app_context():
        db.create_all()
        seed_categories()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_user(app):
    u = User(name="Admin User", email="admin@test.in", role="admin")
    u.set_password("Admin@123")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture()
def seller_user(app):
    u = User(name="ABC Owner", email="seller@abc.in", role="seller", phone="9999900001")
    u.set_password("Seller@123")
    db.session.add(u)
    db.session.flush()
    biz = Business(
        owner_id=u.id,
        business_name="ABC Stationery Shop",
        business_type="Wholesaler",
        location="Pune, Maharashtra",
        verification_status="verified",
    )
    db.session.add(biz)
    db.session.commit()
    return u


@pytest.fixture()
def buyer_user(app):
    u = User(name="XYZ Buyer", email="buyer@xyz.in", role="buyer", phone="9999900002")
    u.set_password("Buyer@123")
    db.session.add(u)
    db.session.flush()
    biz = Business(
        owner_id=u.id,
        business_name="XYZ Book Store",
        business_type="Retailer",
        location="Pune, Maharashtra",
        verification_status="verified",
    )
    db.session.add(biz)
    db.session.commit()
    return u


@pytest.fixture()
def second_buyer(app):
    u = User(name="Second Buyer", email="buyer2@metro.in", role="buyer")
    u.set_password("Buyer@123")
    db.session.add(u)
    db.session.flush()
    biz = Business(
        owner_id=u.id,
        business_name="Metro Retailers",
        business_type="Retailer",
        location="Mumbai, Maharashtra",
        verification_status="verified",
    )
    db.session.add(biz)
    db.session.commit()
    return u


@pytest.fixture()
def sample_listing(app, seller_user):
    from models.category import Category

    cat = Category.query.filter_by(slug="stationery-office").first()
    product = Product(
        business_id=seller_user.business.id,
        product_name="Notebooks",
        sku="NB-100",
        category_id=cat.id,
        description="180-page ruled notebooks",
        unit="notebooks",
        reference_mrp=35.0,
    )
    db.session.add(product)
    db.session.flush()

    inv = Inventory(
        business_id=seller_user.business.id,
        product_id=product.id,
        batch_code="LOT-NB-01",
        warehouse_location="Pune, Maharashtra",
        total_quantity=100,
        available_quantity=100,
        reserved_quantity=0,
        completed_quantity=0,
    )
    db.session.add(inv)
    db.session.flush()

    lst = Listing(
        listing_code="LST-NB01",
        inventory_id=inv.id,
        quantity=100,
        initial_quantity=100,
        min_order_quantity=10,
        expected_price=26.0,
        original_price=35.0,
        condition="New - Overstock",
        location="Pune, Maharashtra",
        status="active",
    )
    db.session.add(lst)
    db.session.commit()
    return lst


def login_as(client, email: str, password: str):
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )
