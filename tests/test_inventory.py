from models.category import Category
from models.inventory import Inventory
from models.product import Product
from extensions import db
from tests.conftest import login_as


def test_inventory_batch_creation_and_adjustment(client, seller_user):
    cat = Category.query.first()
    prod = Product(
        business_id=seller_user.business.id,
        product_name="Kraft Shipping Tape",
        sku="TAPE-48",
        category_id=cat.id,
        unit="rolls",
    )
    db.session.add(prod)
    db.session.commit()

    login_as(client, "seller@abc.in", "Seller@123")
    resp = client.post(
        "/inventory/add",
        data={
            "product_id": prod.id,
            "total_quantity": "200",
            "batch_code": "LOT-TP-200",
            "warehouse_location": "Pune, Maharashtra",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    inv = Inventory.query.filter_by(batch_code="LOT-TP-200").first()
    assert inv is not None
    assert inv.available_quantity == 200

    # Adjust +50 units
    adj_resp = client.post(
        f"/inventory/{inv.id}/edit",
        data={"adjustment_mode": "add", "quantity_change": "50", "note": "Count correction"},
        follow_redirects=True,
    )
    assert adj_resp.status_code == 200
    db.session.refresh(inv)
    assert inv.total_quantity == 250
    assert inv.available_quantity == 250
    assert len(inv.movements) == 2

def test_buyer_forbidden_from_inventory_management(client, buyer_user):
    from tests.conftest import login_as

    login_as(client, 'buyer@xyz.in', 'Buyer@123')
    assert client.get('/inventory/').status_code == 403

def test_seller_inventory_list_renders_with_summary(client, sample_listing, seller_user):
    from tests.conftest import login_as

    login_as(client, 'seller@abc.in', 'Seller@123')
    res = client.get('/inventory/')
    assert res.status_code == 200 and b'LOT-NB-01' in res.data
