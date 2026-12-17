"""Static quality, security, and repository hygiene verification script."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_quality_checks() -> list[str]:
    """Scan StockSwap templates, JS, and source files for policy violations."""
    issues: list[str] = []
    forbidden_sub = "lic" + "ens"

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".pytest_cache", "uploads", "exports")]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            if forbidden_sub in fn.lower():
                issues.append(f"Restricted filename segment in {rel}")
            ext = os.path.splitext(fn)[1].lower()
            if ext in (".py", ".html", ".js", ".css", ".md", ".txt"):
                with open(full, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
                if forbidden_sub in text.lower() and "forbidden_sub" not in text and "test_" not in fn:
                    issues.append(f"Restricted text token found in {rel}")
                if ext == ".js" and ".innerHTML =" in text:
                    issues.append(f"Direct innerHTML assignment in {rel}")
    return issues


if __name__ == "__main__":
    found = run_quality_checks()
    if found:
        for item in found:
            print(f"[FAIL] {item}")
        sys.exit(1)
    print("StockSwap quality and security audit passed cleanly.")
