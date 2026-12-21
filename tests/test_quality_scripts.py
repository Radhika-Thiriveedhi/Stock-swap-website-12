"""Automated checks verifying static audit and smoke scripts pass."""

from __future__ import annotations

from scripts.check_quality import run_quality_checks


def test_quality_auditor_passes_without_issues():
    assert run_quality_checks() == []

from scripts.verify_platform import run_smoke_verification


def test_smoke_verification_runner_succeeds():
    res = run_smoke_verification()
    assert res["users"] >= 3 and res["listings"] >= 1

def test_config_audit_flags_disabled_csrf_and_httponly():
    from config import audit_environment_config

    issues = audit_environment_config({'TESTING': False, 'SECRET_KEY': 's' * 32, 'WTF_CSRF_ENABLED': False, 'SESSION_COOKIE_HTTPONLY': False})
    assert len(issues) == 2



def test_day2_verified_hubs_endpoint_smoke_redirect(client):
    assert client.get("/business/api/verified-hubs").status_code == 302
