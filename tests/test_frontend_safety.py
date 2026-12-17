"""Static checks confirming JS files omit raw innerHTML sinks and CSS defines focus rules."""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_js_files_omit_raw_innerhtml_assignment():
    for path in (ROOT / "static" / "js").glob("*.js"):
        src = path.read_text(encoding="utf-8")
        assert ".innerHTML =" not in src



def test_style_css_defines_focus_visible_rules():
    css = (ROOT / "static" / "css" / "style.css").read_text(encoding="utf-8")
    assert ":focus-visible" in css
    main_js = (ROOT / "static" / "js" / "main.js").read_text(encoding="utf-8")
    assert "submitting" in main_js
