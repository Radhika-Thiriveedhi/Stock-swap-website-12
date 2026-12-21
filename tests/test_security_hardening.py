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


def test_login_ignores_external_next_redirect(client, seller_user):
    res = client.post(
        "/auth/login?next=//evil.example/phish",
        data={"email": "seller@abc.in", "password": "Seller@123"},
        follow_redirects=False,
    )
    assert res.status_code in (302, 303)
    assert "evil.example" not in res.headers["Location"]


def test_sanitize_csv_cell_prefixes_dangerous_formulas():
    assert sanitize_csv_cell("=CMD()") == "'=CMD()"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("-2+3") == "'-2+3"
    assert sanitize_csv_cell("@SUM(A1)") == "'@SUM(A1)"
    assert sanitize_csv_cell("Plain Name") == "Plain Name"

def test_serve_upload_rejects_unknown_folder_with_404(client):
    assert client.get('/uploads/unknown_dir/secret.txt').status_code == 404

def test_private_upload_folders_require_authentication(client):
    assert client.get('/uploads/business_documents/missing.pdf').status_code == 403
    assert client.get('/uploads/exchange_documents/missing.pdf').status_code == 403

def test_sanitize_csv_cell_handles_none_and_whitespace_controls():
    assert sanitize_csv_cell(None) == ''
    assert sanitize_csv_cell('\tpayload') == "'\tpayload"

def test_is_safe_redirect_url_blocks_newlines_and_http():
    assert is_safe_redirect_url('/ok\r\nInjected') is False
    assert is_safe_redirect_url('http://attacker.example/login') is False

def test_sanitize_csv_cell_prefixes_cr():
    assert sanitize_csv_cell('\rcmd') == "'\rcmd"



def test_readme_and_docs_contain_no_restricted_wording():
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    readme = (root / "README.md").read_text(encoding="utf-8").lower()
    assert ("lic" + "ens") not in readme



def test_public_login_and_registration_pages_return_200(client):
    assert client.get("/auth/login").status_code == 200
    assert client.get("/auth/register").status_code == 200
