# StockSwap JSON API Reference

| Endpoint | Method | Auth Required | Purpose |
|---|---|---|---|
| `/health` | `GET` | No | Database liveness probe |
| `/api/workspace/summary` | `GET` | Yes | Marketplace entity and GMV totals |
| `/listings/api/filter` | `GET` | Yes | Filtered active surplus lots |
| `/exchanges/api/<id>/summary` | `GET` | Party / Admin | Authorized exchange summary |
| `/notifications/api/summary` | `GET` | Yes | Unread & total notification counts |
| `/transactions/api/summary` | `GET` | Yes | Scoped deal totals and volume |
| `/business/api/verified-count` | `GET` | Yes | Count of verified hubs |
| `/listings/api/<id>/liquidity` | `GET` | Yes | Per-lot remaining share and bulk readiness |
| `/reports/api/liquidity-summary` | `GET` | Yes | Marketplace-wide active liquidity totals |
| `/negotiations/api/<id>/metrics` | `GET` | Party / Admin | Counter-offer counts and price spread |
| `/business/api/verified-hubs` | `GET` | Yes | Verified suppliers by type and city |
