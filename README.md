# StockSwap – B2B Excess Inventory Exchange Platform

StockSwap is a full-stack B2B surplus stock marketplace built with **Python, Flask, SQLite, SQLAlchemy, Bootstrap 5, and Chart.js**. Businesses with excess warehouse inventory publish verifiable lots, and trade buyers discover best-fit suppliers using the built-in **Smart Stock Matching Engine**, negotiate unit pricing, and confirm deals backed by atomic stock reservations.

---

## Key Features

- **Three Dedicated Trade Roles**:
  - **Business Owner / Seller**: Register business profiles, manage SKU catalogs, track warehouse batches (`total`, `available`, `reserved`, `completed`), publish surplus listings, respond to buyer requests, and send counter-offers.
  - **Business Buyer**: Browse and filter excess lots, run weighted multi-factor Smart Stock Matching (with combined split-lot suggestions), submit quantity requests, negotiate prices, and track fulfillment.
  - **Administrator**: Verify business profiles and credentials, manage user accounts, review and moderate reported listings, monitor exchange requests, and sweep expired reservation holds.
- **Smart Stock Matching Engine (Zero External AI APIs)**:
  - Ranks listings on a 100-point weighted score across Product Name & Category Relevance (`35`), Quantity Fulfillment (`25`), Hub Location & Haversine Distance (`15`), Price Competitiveness (`15`), and Condition & Supplier Verification (`10`).
  - Automatically generates multi-supplier **Split-Lot Plans** when a single listing cannot satisfy bulk buyer demand.
- **Atomic Stock Reservation & Audit Ledger**:
  - Conditional database updates prevent concurrent buyers from reserving the same inventory units.
  - Confirming an exchange moves units from `available` to `reserved` and reduces listing quantity; cancelling or expiring releases reserved stock back to the marketplace.
- **Humanized Warm Mercantile Interface**:
  - Styled with warm ivory paper, deep mercantile pine green, terracotta ochre, and espresso ink — avoiding heavy AI-blue color schemes.

---

## Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed demo data (optional; app also auto-seeds on first launch)
python seed_data.py

# 3. Start the server
python app.py
```

Open **`http://127.0.0.1:5000`** in your browser.

---

## Pre-Seeded Demo Workstations

| Role | Business | Email | Password |
|---|---|---|---|
| **Seller** | ABC Stationery Shop (Pune) | `seller@abcstationery.in` | `Seller@123` |
| **Buyer** | XYZ Book Store (Pune) | `buyer@xyzbooks.in` | `Buyer@123` |
| **Admin** | Platform Operations Desk | `admin@stockswap.in` | `Admin@123` |

---

## Running Automated Tests

```bash
pytest -v
```


## Architecture & Security Documentation
- [Architecture Specification](docs/ARCHITECTURE.md)
- [JSON API Reference](docs/API_REFERENCE.md)
- [Security Controls](docs/SECURITY.md)
- [Testing & QA Manual](docs/TESTING.md)
- Run `python scripts/check_quality.py` and `python scripts/verify_platform.py` before deploying.
- [Deployment Hardening Checklist](docs/DEPLOYMENT.md)
