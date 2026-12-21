# Negotiation Telemetry & Verified Hub Directory

Tracks counter-offer bid velocity, min/max price spread per request, and geographic distribution of verified B2B suppliers.

## Endpoints
- `GET /negotiations/api/<request_id>/metrics`: Party/admin JSON feed with total rounds and pending offer state.
- `GET /business/api/verified-hubs`: Aggregates verified trade hubs across business types and cities.

## Formatting Helpers
- `format_lot_count_label(count)` cleanly formats singular/plural active lot labels without throwing on bad inputs.
- Safe predicates (`is_business_verified_ready`, `has_active_counter_offer`) handle None and empty inputs cleanly.
- Complete Day 2 contributor test sweep passed cleanly.
