# StockSwap Deployment Hardening Checklist

1. Configure a high-entropy `SECRET_KEY` (`>= 32` chars) and set `FLASK_ENV=production`.
2. Ensure `SESSION_COOKIE_SECURE=True`, `SESSION_COOKIE_HTTPONLY=True`, and CSRF protections remain active.
3. Run `python scripts/check_quality.py`, `python scripts/verify_platform.py`, and `pytest -v` cleanly before rollout.

4. Mount `uploads/` and `exports/` on persistent storage with restricted execution bits.
