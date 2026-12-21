"""Isolated runtime smoke verification for StockSwap seeding and health probe."""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, summarize_marketplace_counts
from extensions import db
from seed_data import is_demo_seeded, seed_demo_data


def run_smoke_verification() -> dict[str, int]:
    """Boot testing app in a temporary directory, seed demo entities, and probe /health."""
    with tempfile.TemporaryDirectory() as tmp:
        app = create_app("testing")
        for cfg_key, sub in (
            ("PRODUCT_IMAGE_FOLDER", "p"),
            ("BUSINESS_DOC_FOLDER", "b"),
            ("EXCHANGE_DOC_FOLDER", "e"),
            ("REPORT_EXPORT_FOLDER", "r"),
        ):
            target = os.path.join(tmp, sub)
            os.makedirs(target, exist_ok=True)
            app.config[cfg_key] = target

        with app.app_context():
            seed_demo_data()
            assert is_demo_seeded() is True
            counts = summarize_marketplace_counts()
            assert counts["users"] >= 3 and counts["listings"] >= 1
            client = app.test_client()
            assert client.get("/health").status_code == 200
            assert client.get("/listings/api/filter").status_code in (200, 302)
            db.session.remove()
            db.drop_all()
            return counts


if __name__ == "__main__":
    print(f"StockSwap smoke verification passed: {run_smoke_verification()}")
