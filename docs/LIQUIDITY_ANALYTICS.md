# StockSwap Liquidity & Fulfillment Analytics

Tracks surplus lot remaining sell-through percentages, bulk valuation thresholds, and marketplace-wide active lot liquidity.

## Endpoints
- `GET /listings/api/<id>/liquidity`: Per-lot remaining share, valuation, and `bulk_ready` flag.
- `GET /reports/api/liquidity-summary`: Total open lots, verified lots, available units, and open GMV potential.
