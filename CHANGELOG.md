# StockSwap Changelog

## Phase 1 & Phase 2 Hardening
- Hardened response headers, strict internal redirects, CSV formula neutralization, and sandboxed document uploads.
- Eliminated duplicate SQL query builders, inventory aggregators, and Jinja card blocks via `templates/_macros.html`.
- Added REST summary APIs, offline QA auditors (`scripts/check_quality.py`, `scripts/verify_platform.py`), CI pipeline, and docs.
- Completed Phase 2 security audit scripts, CI pipeline, documentation, and E2E test suite.
- Added per-lot liquidity telemetry, macro rollup endpoint, and phone/price bound validators.
- Added Day 2 negotiation metrics API, verified hub city breakdown, and lot badge helper.
- Finalized Day 2 hardening, API reference sync, deployment checklist, and complete test sweep.
