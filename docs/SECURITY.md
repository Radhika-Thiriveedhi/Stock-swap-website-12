# StockSwap Security Controls

- **Response Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Permissions-Policy`, and `Cross-Origin-Opener-Policy`.
- **Upload Sandboxing**: Private uploaded business/exchange proofs enforce `Content-Security-Policy: sandbox` and attachment disposition.
- **Open Redirect Guard**: `is_safe_redirect_url` restricts redirects to relative internal routes without scheme, netloc, `//`, or backslash.
- **Spreadsheet Safety**: `sanitize_csv_cell` quotes leading `=`, `+`, `-`, `@`, tab, and carriage return values.
