from models.category import Category
from models.product import Product
from tests.conftest import login_as


def test_seller_can_create_edit_and_delete_product(client, seller_user):
    cat = Category.query.first()
    login_as(client, "seller@abc.in", "Seller@123")

    create_resp = client.post(
        "/products/add",
        data={
            "product_name": "A4 Copier Reams",
            "sku": "A4-500",
            "category_id": cat.id,
            "unit": "reams",
            "reference_mrp": "280",
            "description": "75 GSM bright white office paper",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    prod = Product.query.filter_by(sku="A4-500").first()
    assert prod is not None

    edit_resp = client.post(
        f"/products/{prod.id}/edit",
        data={
            "product_name": "A4 Copier Reams Pro",
            "sku": "A4-500",
            "category_id": cat.id,
            "unit": "reams",
            "reference_mrp": "295",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"A4 Copier Reams Pro" in edit_resp.data

    del_resp = client.post(f"/products/{prod.id}/delete", follow_redirects=True)
    assert del_resp.status_code == 200
    assert Product.query.filter_by(sku="A4-500").first() is None

def test_buyer_cannot_access_seller_product_catalog(client, buyer_user):
    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/products/').status_code == 403

def test_add_product_invalid_category_returns_400(client, seller_user):
    login_as(client, 'seller@abc.in', 'Seller@123')
    res = client.post('/products/add', data={'product_name': 'Tape Roll', 'category_id': '999999'})
    assert res.status_code == 400

def test_seller_can_view_own_product_edit_page(client, sample_listing, seller_user):
    login_as(client, 'seller@abc.in', 'Seller@123')
    pid = sample_listing.product.id
    assert client.get(f'/products/{pid}/edit').status_code == 200
