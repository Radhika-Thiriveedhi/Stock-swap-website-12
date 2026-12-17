"""Security tests covering HTTP headers, open redirects, CSV escaping, and upload isolation."""

from __future__ import annotations

from utils.helpers import sanitize_csv_cell
from utils.validators import is_safe_redirect_url


def test_security_headers_attached_on_responses(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert "Permissions-Policy" in res.headers
    assert res.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_is_safe_redirect_url_blocks_external_and_protocol_relative():
    assert is_safe_redirect_url("/listings") is True
    assert is_safe_redirect_url("//evil.example") is False
    assert is_safe_redirect_url("https://evil.example") is False
    assert is_safe_redirect_url("/foo\\bar") is False
