"""Automated checks verifying static audit and smoke scripts pass."""

from __future__ import annotations

from scripts.check_quality import run_quality_checks


def test_quality_auditor_passes_without_issues():
    assert run_quality_checks() == []
