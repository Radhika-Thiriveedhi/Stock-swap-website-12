# StockSwap Phase 1 QA Verification Ledger

- Verified `test/demo-seed-and-diagnostics` in `tests/test_demo_seed.py`.
- Verified `test/auth-invalid-login-401` in `tests/test_auth.py`.
- Verified `test/auth-deactivated-user-403` in `tests/test_auth.py`.
- Verified `test/auth-forgot-password-flow` in `tests/test_auth.py`.
- Verified `test/business-unauthenticated-redirect` in `tests/test_business.py`.
- Verified `test/business-missing-id-404` in `tests/test_business.py`.
- Verified `test/products-buyer-forbidden-403` in `tests/test_products.py`.
- Verified `test/products-invalid-category-400` in `tests/test_products.py`.
- Verified `test/inventory-buyer-forbidden-403` in `tests/test_inventory.py`.
- Verified `test/listings-api-empty-query` in `tests/test_api_endpoints.py`.
- Verified `test/exchange-summary-unauthorized-403` in `tests/test_api_endpoints.py`.
- Verified `test/notifications-api-summary-counts` in `tests/test_api_endpoints.py`.
- Verified `test/matching-api-json-endpoint` in `tests/test_stock_matching.py`.
- Verified `test/validators-positive-bounds` in `tests/test_helpers_extended.py`.
- Verified `test/validators-gst-and-email` in `tests/test_helpers_extended.py`.
- Verified `test/security-upload-unknown-folder-404` in `tests/test_security_hardening.py`.
- Verified `test/security-upload-doc-requires-auth` in `tests/test_security_hardening.py`.
- Verified `test/security-csv-empty-cell-safe` in `tests/test_security_hardening.py`.
