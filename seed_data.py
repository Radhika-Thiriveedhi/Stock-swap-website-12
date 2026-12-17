import os
from datetime import date, timedelta

from models import utc_now
from extensions import db
from models.activity_log import ActivityLog
from models.business import Business
from models.category import Category
from models.exchange_request import ExchangeRequest
from models.inventory import Inventory, InventoryMovement
from models.listing import Listing, ListingReport
from models.negotiation import Negotiation
from models.notification import Notification
from models.product import Product
from models.transaction import Transaction
from models.user import User


CATEGORIES = [
    ("Stationery & Office Supplies", "stationery-office", "Notebooks, paper reams, printing consumables, desk supplies", "bi-journal-richtext"),
    ("Packaging & Corrugated Boxes", "packaging-boxes", "Cartons, bubble wrap, stretch films, kraft mailers, tapes", "bi-box-seam"),
    ("Hardware & Fasteners", "hardware-fasteners", "Industrial bolts, hinges, safety gear, hand tools", "bi-tools"),
    ("Electronics & Components", "electronics-components", "LED drivers, cables, adapters, thermal printers, relays", "bi-cpu"),
    ("Textiles & Garment Surplus", "textiles-garments", "Cotton fabric rolls, plain tees, aprons, uniform stock", "bi-scissors"),
    ("Hospitality & Food Packaging", "hospitality-packaging", "Food-grade containers, kraft bowls, glassware, napkins", "bi-cup-straw"),
]


def seed_categories():
    """Ensure standard B2B categories exist idempotently."""
    created = {}
    for name, slug, desc, icon in CATEGORIES:
        cat = Category.query.filter_by(slug=slug).first()
        if not cat:
            cat = Category(category_name=name, slug=slug, description=desc, icon_name=icon)
            db.session.add(cat)
            db.session.flush()
        created[slug] = cat
    db.session.commit()
    return created


def is_demo_seeded() -> bool:
    return User.query.count() > 0


def seed_demo_data():
    """Populate realistic B2B businesses, inventory lots, and the ABC/XYZ example exchange."""
    if User.query.count() > 0:
        return False

    cats = seed_categories()

    # 1. Administrator
    admin = User(name="Aarav Mehta", email="admin@stockswap.in", role="admin", phone="+91 98200 10001")
    admin.set_password("Admin@123")
    db.session.add(admin)

    # 2. Primary Demo Seller: ABC Stationery Shop (exact prompt example!)
    seller_abc = User(name="Rajesh Kulkarni", email="seller@abcstationery.in", role="seller", phone="+91 98220 44510")
    seller_abc.set_password("Seller@123")
    db.session.add(seller_abc)

    # 3. Secondary Sellers across India
    seller_pack = User(name="Neha Desai", email="neha@packcraft.in", role="seller", phone="+91 98450 22901")
    seller_pack.set_password("Seller@123")
    db.session.add(seller_pack)

    seller_volt = User(name="Vikram Rao", email="vikram@voltsupply.in", role="seller", phone="+91 98801 77412")
    seller_volt.set_password("Seller@123")
    db.session.add(seller_volt)

    # 4. Primary Demo Buyer: XYZ Book Store (exact prompt example!)
    buyer_xyz = User(name="Priya Nair", email="buyer@xyzbooks.in", role="buyer", phone="+91 98111 33490")
    buyer_xyz.set_password("Buyer@123")
    db.session.add(buyer_xyz)

    buyer_metro = User(name="Karan Malhotra", email="karan@metroretail.in", role="buyer", phone="+91 98102 65220")
    buyer_metro.set_password("Buyer@123")
    db.session.add(buyer_metro)

    db.session.flush()

    now = utc_now()

    # Business Profiles
    biz_abc = Business(
        owner_id=seller_abc.id,
        business_name="ABC Stationery Shop",
        business_type="Wholesaler",
        location="Pune, Maharashtra",
        address="Plot 14, Timber Market Wholesale Complex, Bhavani Peth",
        pincode="411042",
        gst_number="27AABCA4512R1Z8",
        contact_email="dispatch@abcstationery.in",
        contact_phone="+91 98220 44510",
        description="Regional stationery & academic paper distributor liquidating seasonal institutional overstock.",
        verification_status="verified",
        verified_by=admin.id,
        verified_at=now - timedelta(days=18),
    )
    biz_pack = Business(
        owner_id=seller_pack.id,
        business_name="PackCraft Corrugated Co.",
        business_type="Manufacturer",
        location="Mumbai, Maharashtra",
        address="Unit 8, MIDC Industrial Area, Andheri East",
        pincode="400093",
        gst_number="27AAECP7821K1Z3",
        contact_email="orders@packcraft.in",
        contact_phone="+91 98450 22901",
        description="Direct corrugated carton and eco-kraft shipping mailer manufacturer clearing cancelled export lots.",
        verification_status="verified",
        verified_by=admin.id,
        verified_at=now - timedelta(days=12),
    )
    biz_volt = Business(
        owner_id=seller_volt.id,
        business_name="VoltEdge Industrial Supply",
        business_type="Distributor",
        location="Bengaluru, Karnataka",
        address="42 Peenya Phase II Industrial Estate",
        pincode="560058",
        gst_number="29AABCV3319N1Z5",
        contact_email="trade@voltsupply.in",
        contact_phone="+91 98801 77412",
        description="Surplus electrical components, LED commercial drivers, and hardware fasteners.",
        verification_status="pending",
    )
    biz_xyz = Business(
        owner_id=buyer_xyz.id,
        business_name="XYZ Book Store",
        business_type="Retailer",
        location="Pune, Maharashtra",
        address="Shop 6, FC Road Commercial Arcade",
        pincode="411004",
        gst_number="27AAACX9102M1Z1",
        contact_email="procurement@xyzbooks.in",
        contact_phone="+91 98111 33490",
        description="Multi-branch academic bookstore chain sourcing notebooks and stationery lots.",
        verification_status="verified",
        verified_by=admin.id,
        verified_at=now - timedelta(days=14),
    )
    biz_metro = Business(
        owner_id=buyer_metro.id,
        business_name="Metro Mart Enterprises",
        business_type="Retailer",
        location="Delhi, NCR",
        address="B-19 Okhla Industrial Phase 1",
        pincode="110020",
        gst_number="07AAACM5543Q1Z2",
        contact_email="buying@metroretail.in",
        contact_phone="+91 98102 65220",
        description="Bulk sourcing desk for regional general trade stores & logistics kits.",
        verification_status="verified",
        verified_by=admin.id,
        verified_at=now - timedelta(days=9),
    )

    db.session.add_all([biz_abc, biz_pack, biz_volt, biz_xyz, biz_metro])
    db.session.flush()

    # Products
    p_notebooks = Product(
        business_id=biz_abc.id,
        product_name="A4 Ruled Spiral Notebooks (180 Pages)",
        sku="ABC-NB-180",
        category_id=cats["stationery-office"].id,
        description="70 GSM natural shade paper, laminated kraft cover, 180 ruled pages. Factory sealed bundles.",
        unit="notebooks",
        reference_mrp=38.0,
    )
    p_paper = Product(
        business_id=biz_abc.id,
        product_name="75 GSM A4 Copier Paper Reams (500 Sheets)",
        sku="ABC-PPR-A4",
        category_id=cats["stationery-office"].id,
        description="Bright archival office printing paper, moisture-wrapped reams in master cartons.",
        unit="reams",
        reference_mrp=290.0,
    )
    p_pens = Product(
        business_id=biz_abc.id,
        product_name="Fine-Point Gel Pen Retail Boxes (20s)",
        sku="ABC-PEN-20",
        category_id=cats["stationery-office"].id,
        description="Smooth quick-dry 0.5mm black ink pens, sealed counter display boxes.",
        unit="boxes",
        reference_mrp=220.0,
    )
    p_cartons = Product(
        business_id=biz_pack.id,
        product_name="5-Ply Heavy Duty Shipping Cartons (18x14x12 in)",
        sku="PKC-BOX-5P",
        category_id=cats["packaging-boxes"].id,
        description="Virgin kraft 5-ply corrugated boxes rated up to 22 kg load. Cancelled e-commerce export run.",
        unit="cartons",
        reference_mrp=62.0,
    )
    p_tape = Product(
        business_id=biz_pack.id,
        product_name="BOPP Brown Packaging Tape 48mm x 65m (Pack of 6)",
        sku="PKC-TAPE-48",
        category_id=cats["packaging-boxes"].id,
        description="High-tack acrylic adhesive carton sealing tape rolls.",
        unit="packs",
        reference_mrp=340.0,
    )
    p_bowls = Product(
        business_id=biz_pack.id,
        product_name="Compostable Bagasse Takeaway Bowls 500ml (50 pcs)",
        sku="PKC-BWL-500",
        category_id=cats["hospitality-packaging"].id,
        description="Unbleached sugarcane fiber bowls with snap-fit lids.",
        unit="packs",
        reference_mrp=310.0,
    )
    p_led = Product(
        business_id=biz_volt.id,
        product_name="24W Commercial LED Panel Drivers (IP44)",
        sku="VLT-LED-24W",
        category_id=cats["electronics-components"].id,
        description="Constant-current isolated drivers with surge protection up to 4kV.",
        unit="units",
        reference_mrp=420.0,
    )
    p_gloves = Product(
        business_id=biz_volt.id,
        product_name="Nitrile-Coated Warehouse Grip Gloves (Pair)",
        sku="VLT-GLV-09",
        category_id=cats["hardware-fasteners"].id,
        description="EN388 abrasion-resistant safety work gloves, size L, poly-bagged.",
        unit="pairs",
        reference_mrp=135.0,
    )

    db.session.add_all([p_notebooks, p_paper, p_pens, p_cartons, p_tape, p_bowls, p_led, p_gloves])
    db.session.flush()

    # Inventory Batches
    # Prompt example: 100 units initially -> 70 reserved/confirmed -> 30 remaining available!
    inv_notebooks = Inventory(
        business_id=biz_abc.id,
        product_id=p_notebooks.id,
        batch_code="LOT-NB-100",
        warehouse_location="Pune, Maharashtra",
        total_quantity=100,
        available_quantity=30,
        reserved_quantity=70,
        completed_quantity=0,
        unit_cost=19.0,
        reorder_note="Institutional semester surplus lot",
    )
    inv_paper = Inventory(
        business_id=biz_abc.id,
        product_id=p_paper.id,
        batch_code="LOT-A4-400",
        warehouse_location="Pune, Maharashtra",
        total_quantity=400,
        available_quantity=400,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=185.0,
    )
    inv_pens = Inventory(
        business_id=biz_abc.id,
        product_id=p_pens.id,
        batch_code="LOT-PEN-150",
        warehouse_location="Pune, Maharashtra",
        total_quantity=150,
        available_quantity=150,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=115.0,
    )
    inv_cartons = Inventory(
        business_id=biz_pack.id,
        product_id=p_cartons.id,
        batch_code="LOT-BOX-850",
        warehouse_location="Mumbai, Maharashtra",
        total_quantity=850,
        available_quantity=850,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=34.0,
    )
    inv_tape = Inventory(
        business_id=biz_pack.id,
        product_id=p_tape.id,
        batch_code="LOT-TAP-220",
        warehouse_location="Mumbai, Maharashtra",
        total_quantity=220,
        available_quantity=220,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=195.0,
    )
    inv_bowls = Inventory(
        business_id=biz_pack.id,
        product_id=p_bowls.id,
        batch_code="LOT-BWL-300",
        warehouse_location="Mumbai, Maharashtra",
        total_quantity=300,
        available_quantity=300,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=175.0,
    )
    inv_led = Inventory(
        business_id=biz_volt.id,
        product_id=p_led.id,
        batch_code="LOT-LED-180",
        warehouse_location="Bengaluru, Karnataka",
        total_quantity=180,
        available_quantity=180,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=240.0,
    )
    inv_gloves = Inventory(
        business_id=biz_volt.id,
        product_id=p_gloves.id,
        batch_code="LOT-GLV-500",
        warehouse_location="Bengaluru, Karnataka",
        total_quantity=500,
        available_quantity=500,
        reserved_quantity=0,
        completed_quantity=0,
        unit_cost=65.0,
    )

    db.session.add_all([inv_notebooks, inv_paper, inv_pens, inv_cartons, inv_tape, inv_bowls, inv_led, inv_gloves])
    db.session.flush()

    # Listings
    lst_notebooks = Listing(
        listing_code="LST-NB100",
        inventory_id=inv_notebooks.id,
        quantity=30,
        initial_quantity=100,
        min_order_quantity=10,
        expected_price=26.0,
        original_price=38.0,
        condition="New - Overstock",
        location="Pune, Maharashtra",
        notes="100-unit seasonal notebook overstock; 70 units already matched with XYZ Book Store.",
        status="active",
        views_count=48,
    )
    lst_paper = Listing(
        listing_code="LST-PPR400",
        inventory_id=inv_paper.id,
        quantity=400,
        initial_quantity=400,
        min_order_quantity=20,
        expected_price=215.0,
        original_price=290.0,
        condition="New - Overstock",
        location="Pune, Maharashtra",
        notes="Palletized in 5-ream bundles. Immediate dock pickup available.",
        status="active",
        views_count=64,
    )
    lst_pens = Listing(
        listing_code="LST-PEN150",
        inventory_id=inv_pens.id,
        quantity=150,
        initial_quantity=150,
        min_order_quantity=10,
        expected_price=145.0,
        original_price=220.0,
        condition="Seasonal Surplus",
        location="Pune, Maharashtra",
        notes="Back-to-school overstock in crisp counter-display packs.",
        status="active",
        views_count=29,
    )
    lst_cartons = Listing(
        listing_code="LST-BOX850",
        inventory_id=inv_cartons.id,
        quantity=850,
        initial_quantity=850,
        min_order_quantity=50,
        expected_price=42.0,
        original_price=62.0,
        condition="New - Overstock",
        location="Mumbai, Maharashtra",
        notes="Flat-packed in straps of 25. Clean unprinted kraft exterior.",
        status="active",
        views_count=91,
    )
    lst_tape = Listing(
        listing_code="LST-TAP220",
        inventory_id=inv_tape.id,
        quantity=220,
        initial_quantity=220,
        min_order_quantity=10,
        expected_price=235.0,
        original_price=340.0,
        condition="New - Packaging Damage",
        location="Mumbai, Maharashtra",
        notes="Outer master carton slightly scuffed; inner 6-roll sleeves factory sealed.",
        status="active",
        views_count=37,
    )
    lst_bowls = Listing(
        listing_code="LST-BWL300",
        inventory_id=inv_bowls.id,
        quantity=300,
        initial_quantity=300,
        min_order_quantity=15,
        expected_price=218.0,
        original_price=310.0,
        condition="Near Expiry",
        location="Mumbai, Maharashtra",
        expiry_date=date.today() + timedelta(days=240),
        notes="Compostable tableware batch from cancelled festival catering order.",
        status="active",
        views_count=41,
    )
    lst_led = Listing(
        listing_code="LST-LED180",
        inventory_id=inv_led.id,
        quantity=180,
        initial_quantity=180,
        min_order_quantity=10,
        expected_price=285.0,
        original_price=420.0,
        condition="Open Box",
        location="Bengaluru, Karnataka",
        notes="Tested OEM bulk tray pack; 1-year seller replacement warranty.",
        status="active",
        views_count=53,
    )
    lst_gloves = Listing(
        listing_code="LST-GLV500",
        inventory_id=inv_gloves.id,
        quantity=500,
        initial_quantity=500,
        min_order_quantity=25,
        expected_price=82.0,
        original_price=135.0,
        condition="New - Overstock",
        location="Bengaluru, Karnataka",
        notes="Great fit for warehouse fulfillment teams.",
        status="active",
        views_count=33,
    )

    db.session.add_all([lst_notebooks, lst_paper, lst_pens, lst_cartons, lst_tape, lst_bowls, lst_led, lst_gloves])
    db.session.flush()

    # Movements for notebooks batch (showing 100 -> 70 reserved -> 30 remaining)
    db.session.add_all([
        InventoryMovement(
            inventory_id=inv_notebooks.id,
            actor_id=seller_abc.id,
            movement_type="initial",
            quantity_delta=100,
            available_after=100,
            reserved_after=0,
            reference="LOT-NB-100",
            note="Opening surplus stock registered by ABC Stationery Shop",
            created_at=now - timedelta(days=3),
        ),
        InventoryMovement(
            inventory_id=inv_notebooks.id,
            actor_id=buyer_xyz.id,
            movement_type="reserved",
            quantity_delta=-70,
            available_after=30,
            reserved_after=70,
            reference="EXC-ABCXYZ",
            note="Reserved 70 notebooks for confirmed exchange with XYZ Book Store",
            created_at=now - timedelta(hours=6),
        ),
    ])

    # Prompt Example Exchange Request & Confirmed Negotiation (70 notebooks @ ₹23 = ₹1,610)
    exc_example = ExchangeRequest(
        reference_code="EXC-ABCXYZ",
        listing_id=lst_notebooks.id,
        buyer_id=buyer_xyz.id,
        buyer_business_id=biz_xyz.id,
        seller_id=seller_abc.id,
        seller_business_id=biz_abc.id,
        requested_quantity=70,
        offered_price=23.0,
        agreed_price=23.0,
        message="Looking for 70 ruled A4 notebooks for our FC Road branch back-to-college counter.",
        delivery_preference="Buyer Pickup",
        expected_by_date=date.today() + timedelta(days=2),
        status="confirmed",
        reserved_at=now - timedelta(hours=6),
        expires_at=now + timedelta(days=14),
        created_at=now - timedelta(hours=10),
    )
    db.session.add(exc_example)
    db.session.flush()

    neg_1 = Negotiation(
        request_id=exc_example.id,
        sender_id=buyer_xyz.id,
        offered_price=25.0,
        proposed_quantity=70,
        message="Requesting 70 notebooks at ₹25 per unit for quick local pickup.",
        status="countered",
        created_at=now - timedelta(hours=10),
        responded_at=now - timedelta(hours=8),
    )
    neg_2 = Negotiation(
        request_id=exc_example.id,
        sender_id=seller_abc.id,
        offered_price=23.0,
        proposed_quantity=70,
        message="We appreciate direct warehouse pickup — happy to close all 70 units at ₹23/unit.",
        status="accepted",
        created_at=now - timedelta(hours=8),
        responded_at=now - timedelta(hours=6),
    )
    db.session.add_all([neg_1, neg_2])

    txn_example = Transaction(
        transaction_code="TXN-2026-1610",
        request_id=exc_example.id,
        seller_id=seller_abc.id,
        buyer_id=buyer_xyz.id,
        seller_business_id=biz_abc.id,
        buyer_business_id=biz_xyz.id,
        listing_id=lst_notebooks.id,
        final_quantity=70,
        final_price=23.0,
        total_amount=1610.0,
        status="confirmed",
        notes="Confirmed at ₹23/unit for 70 notebooks. 30 notebooks remain open in Lot LOT-NB-100.",
        confirmed_at=now - timedelta(hours=6),
    )
    db.session.add(txn_example)

    # Active pending negotiation so logged-in Seller & Buyer immediately see open negotiations!
    exc_active = ExchangeRequest(
        reference_code="EXC-PKC200",
        listing_id=lst_cartons.id,
        buyer_id=buyer_metro.id,
        buyer_business_id=biz_metro.id,
        seller_id=seller_pack.id,
        seller_business_id=biz_pack.id,
        requested_quantity=200,
        offered_price=39.0,
        message="Need 200 heavy-duty cartons shipped to Okhla hub before next Monday.",
        delivery_preference="Third-Party Logistics",
        expected_by_date=date.today() + timedelta(days=5),
        status="negotiating",
        created_at=now - timedelta(hours=4),
    )
    db.session.add(exc_active)
    db.session.flush()

    db.session.add_all([
        Negotiation(
            request_id=exc_active.id,
            sender_id=buyer_metro.id,
            offered_price=37.5,
            proposed_quantity=200,
            message="Can take 200 flat-packed cartons at ₹37.50/carton.",
            status="countered",
            created_at=now - timedelta(hours=4),
            responded_at=now - timedelta(hours=2),
        ),
        Negotiation(
            request_id=exc_active.id,
            sender_id=seller_pack.id,
            offered_price=39.0,
            proposed_quantity=200,
            message="Export-grade 5-ply stock; best floor rate for 200 units is ₹39/carton.",
            status="pending",
            created_at=now - timedelta(hours=2),
        ),
    ])

    # Open request for ABC Stationery so Seller demo account has an incoming request to act on!
    exc_paper = ExchangeRequest(
        reference_code="EXC-XYZ080",
        listing_id=lst_paper.id,
        buyer_id=buyer_xyz.id,
        buyer_business_id=biz_xyz.id,
        seller_id=seller_abc.id,
        seller_business_id=biz_abc.id,
        requested_quantity=80,
        offered_price=205.0,
        message="Interested in 80 A4 reams alongside our notebook pickup.",
        delivery_preference="Buyer Pickup",
        expected_by_date=date.today() + timedelta(days=3),
        status="pending",
        created_at=now - timedelta(hours=1),
    )
    db.session.add(exc_paper)
    db.session.flush()
    db.session.add(
        Negotiation(
            request_id=exc_paper.id,
            sender_id=buyer_xyz.id,
            offered_price=205.0,
            proposed_quantity=80,
            message="Offering ₹205/ream for 80 reams combined pickup.",
            status="pending",
            created_at=now - timedelta(hours=1),
        )
    )

    # Sample listing report so admin sees moderation workflow in action
    rep = ListingReport(
        listing_id=lst_led.id,
        reporter_id=buyer_metro.id,
        reason="Verification pending & open-box warranty query",
        details="Seller profile is still pending verification; please confirm warranty documentation for OEM tray units.",
        status="open",
    )
    lst_led.is_reported = True
    lst_led.report_count = 1
    db.session.add(rep)

    # Notifications
    db.session.add_all([
        Notification(
            user_id=seller_abc.id,
            title="New Exchange Request",
            message="XYZ Book Store requested 80 reams of 75 GSM A4 Copier Paper at ₹205/ream.",
            category="exchange",
            link_url=f"/exchanges/{exc_paper.id}",
        ),
        Notification(
            user_id=buyer_xyz.id,
            title="Exchange Confirmed",
            message="ABC Stationery Shop confirmed 70 notebooks at ₹23/unit (Total ₹1,610).",
            category="exchange",
            link_url=f"/transactions/{txn_example.id}",
        ),
        Notification(
            user_id=admin.id,
            title="Pending Verification & Report",
            message="VoltEdge Industrial Supply awaits profile verification and has 1 listing flagged for review.",
            category="verification",
            link_url="/admin/verification",
        ),
    ])

    db.session.add(
        ActivityLog(
            user_id=seller_abc.id,
            action="Confirmed stock exchange",
            entity_type="transaction",
            entity_id=txn_example.id,
            details="TXN-2026-1610: 70 notebooks @ ₹23 = ₹1,610 (30 units remaining)",
        )
    )

    db.session.commit()
    return True


if __name__ == "__main__":
    from app import create_app

    app = create_app()
    with app.app_context():
        db.create_all()
        seeded = seed_demo_data()
        print("StockSwap database seeded." if seeded else "Database already contains records.")
