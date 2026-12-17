# StockSwap Architecture Overview

## Layered Structure
- `routes/`: Blueprint HTTP controllers handling request parsing, role/party checks, and redirects.
- `services/`: Business logic modules (`stock_matching.py`, `stock_reservation.py`, `negotiation_service.py`, `report_service.py`).
- `models/`: SQLAlchemy models for businesses, catalogs, inventory batches, listings, requests, offers, and transactions.
- `templates/`: Bootstrap 5 & reusable Jinja components (`templates/_macros.html`).
