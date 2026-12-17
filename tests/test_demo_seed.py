"""Tests for workspace seed helpers and marketplace diagnostics."""

from __future__ import annotations

from app import summarize_marketplace_counts
from seed_data import is_demo_seeded, seed_demo_data


def test_seed_demo_data_populates_and_is_idempotent(app):
    assert is_demo_seeded() is False
    assert seed_demo_data() is True
    first = summarize_marketplace_counts()
    assert first["users"] >= 3 and first["listings"] >= 1
    assert seed_demo_data() is False
    assert summarize_marketplace_counts() == first
