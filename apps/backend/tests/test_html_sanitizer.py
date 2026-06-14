"""Sanitizer-Allowlist: Tabellen/Struktur erlaubt, Angriffsvektoren raus.

Hintergrund: Die Tiptap-Allowlist (Issue #263) war urspruenglich auf
Ueberschriften/Absatz/Liste beschraenkt. Damit liefen die Generator-Vorlagen
(``template_start_html`` → Editor/Vorschau), die fast alle aus Tabellen
bestehen, zu zusammenhanglosem Fliesstext zusammen. Die Allowlist wurde um
Tabellen- und Struktur-Tags erweitert; ``style`` ueberlebt nur fuer eine
Layout-Property-Allowlist. Diese Tests pinnen BEIDE Seiten — Funktion UND
Sicherheit —, damit die Erweiterung nicht versehentlich zum Loch wird.
"""
from __future__ import annotations

from app.services.html_sanitizer import sanitize_template_html as s


# ── Sicherheit: muss strippen ────────────────────────────────────────────────

def test_strips_script_and_event_handlers():
    assert "<script" not in s("<p>Hi<script>alert(1)</script></p>")
    assert "alert" not in s("<p>Hi<script>alert(1)</script></p>")
    assert "onclick" not in s('<td onclick="x()">a</td>')
    assert "onerror" not in s('<span onerror="x()">a</span>')


def test_strips_dangerous_urls_and_embeds():
    assert "javascript" not in s('<a href="javascript:alert(1)">x</a>')
    assert "data:" not in s('<a href="data:text/html,x">x</a>')
    assert "<iframe" not in s('<iframe src="http://evil"></iframe>')
    assert "<style" not in s("<style>body{x}</style><p>a</p>")


def test_style_property_allowlist_blocks_exfil_and_overlay():
    # url() (CSS-Exfil) und position:fixed (Klickjacking-Overlay) duerfen NICHT
    # ueberleben, selbst auf einem erlaubten Tag mit erlaubtem style-Attribut.
    assert "url(" not in s('<td style="background:url(http://evil/x)">a</td>').lower()
    assert "position" not in s('<div style="position:fixed;top:0">x</div>').lower()
    assert "background" not in s('<div style="background:red">x</div>').lower()
    # Layout-Properties bleiben aber erhalten (Zelle im Tabellen-Kontext, sonst
    # strippt nh3 das kontextlose <td> samt Attribut weg).
    assert "width:35%" in s('<table><tr><td style="width:35%">a</td></tr></table>')


# ── Funktion: muss erhalten ──────────────────────────────────────────────────

def test_tables_survive_intact():
    html = (
        '<table class="qpr-table"><thead><tr>'
        "<th>Datum</th><th>Restbestand</th></tr></thead><tbody><tr>"
        '<td class="doc-meta__placeholder">—</td>'
        '<td style="width:35%">5</td></tr></tbody></table>'
    )
    out = s(html)
    for needle in (
        "<table", "qpr-table", "<thead", "<th>", "<td",
        "Restbestand", "width:35%", "doc-meta__placeholder",
    ):
        assert needle in out, (needle, out)


def test_colspan_rowspan_survive_in_table_context():
    out = s('<table><tbody><tr><td colspan="2" rowspan="3">x</td></tr></tbody></table>')
    assert 'colspan="2"' in out
    assert 'rowspan="3"' in out


def test_section_and_hint_box_survive():
    out = s('<section><div class="hint-box hint-box--warn"><strong>Wichtig</strong></div></section>')
    assert "<section" in out
    assert "hint-box--warn" in out
    assert "Wichtig" in out


def test_idempotent():
    html = '<table class="qpr-table"><tr><td style="width:35%">a</td></tr></table>'
    once = s(html)
    assert s(once) == once
