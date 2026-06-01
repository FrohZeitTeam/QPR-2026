"""Sanity-Check: Plausible-Snippet ist im Marketing-Layout eingebaut.

Wir haengen die Tracking-Conversion-Strategie an einen einzigen <script>-Tag
in `apps/marketing/src/layouts/BaseLayout.astro`. Wenn der Tag bei einem
Refactor verloren geht, schweigen die Plausible-Goals — daher dieser Test.
"""

from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
BASE_LAYOUT = REPO_ROOT / "apps" / "marketing" / "src" / "layouts" / "BaseLayout.astro"
WEB_LAYOUT = REPO_ROOT / "apps" / "web" / "app" / "layout.tsx"


def test_marketing_base_layout_has_plausible_script():
    html = BASE_LAYOUT.read_text(encoding="utf-8")
    assert 'data-domain="qpr.froehlichdienste.de"' in html
    assert "plausible.io/js/script.js" in html


def test_marketing_base_layout_has_plausible_queue_shim():
    """Queue-Shim erlaubt window.plausible(...) VOR Script-Load."""
    html = BASE_LAYOUT.read_text(encoding="utf-8")
    assert "window.plausible = window.plausible ||" in html


def test_web_layout_has_plausible_script():
    html = WEB_LAYOUT.read_text(encoding="utf-8")
    assert 'data-domain="qpr.froehlichdienste.de"' in html
    assert "plausible.io/js/script.js" in html
