# StockSwap Liquidity & Fulfillment Analytics

Tracks surplus lot remaining sell-through percentages, bulk valuation thresholds, and marketplace-wide active lot liquidity.

## Endpoints
- `GET /listings/api/<id>/liquidity`: Per-lot remaining share, valuation, and `bulk_ready` flag.
- `GET /reports/api/liquidity-summary`: Total open lots, verified lots, available units, and open GMV potential.

## Validation Helpers
- `is_valid_phone_number(raw)`: Checks 7–15 digit international contact formatting.
- `is_valid_price_range(min_price, max_price)`: Prevents inverted or non-numeric price filter bounds.
- Paused or sold-out lots never satisfy `is_bulk_ready_listing`.
- Day 1 regression verification completed cleanly.
