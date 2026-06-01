"""Server-seitige HTML-Sanitisierung fuer Tiptap-Editor-Inhalte (Drafts/Slots/Versions).

Hintergrund (Welle-2-Review, Issue #263)
---------------------------------------
Die Drafts-/Slots-/Versions-API akzeptiert ``content_html`` aus dem Tiptap-Editor
(Frontend) und persistiert ihn 1:1 in der DB. Pydantic erzwingt nur ein Byte-Limit
(5 MB / 256 KB) — KEINE Inhaltsvalidierung. Damit gilt:

* Ein boeswilliger Client (curl, modifizierter Browser) kann ``<script>``,
  ``<iframe>``, ``<style>`` oder Event-Handler (``onclick="…"``) in den DB-Eintrag
  hochjagen.
* Der gespeicherte HTML-Inhalt geht in mehrere Pfade:
  - WeasyPrint (PDF-Rendering, kein JS, aber CSS-Exfil via @import/data: bleibt
    theoretisch denkbar — siehe ``_safe_url_fetcher``).
  - Frontend-Anzeige im Cockpit (Tiptap parst nochmal, aber der Roundtrip kann
    je nach Konsument variieren — wir verlassen uns nicht auf den Editor als
    Sicherheits-Layer).
  - Spaetere Export-/Druck-Pfade, die heute noch nicht alle abschliessend bekannt
    sind.

Loesung: server-seitige Allowlist via ``nh3`` (Rust-Port von Python-Bleach,
deutlich schneller, halten DoS-Risiko klein).

Allowlist
---------
Strukturell: Ueberschriften (h1-h6), Absatz (p), Listen (ul/ol/li),
Inline-Auszeichnung (strong/em), Zeilenumbruch (br), Links (a) und Variablen-Chips
als ``<span class="variable-chip" data-key="…">`` (Tiptap-Node-Renderer).

Attribute: streng auf ``class``/``data-key`` an ``span``, ``href``/``rel``/``target``
an ``a`` beschraenkt. ``a[href]`` wird zusaetzlich auf erlaubte URL-Schemata
(``http(s)``, ``mailto``, ``tel``) beschraenkt — kein ``javascript:``, kein
``data:``.

Gestrippt: alles, was nicht auf der Liste steht (Tag entfaellt, Inhalt bleibt
erhalten, sofern nh3 das so vorsieht — ``<script>``-Inhalt verschwindet
komplett, weil nh3 ``script`` als Block-Tag fuehrt).
"""
from __future__ import annotations

from collections.abc import Iterable

import nh3


# ── Allowlist ────────────────────────────────────────────────────────────────

_ALLOWED_TAGS: frozenset[str] = frozenset({
    # Strukturelle Blocks
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p",
    "ul", "ol", "li",
    # Inline
    "strong", "em", "br",
    # Links
    "a",
    # Variablen-Chips (Issue #265 — Tiptap-Node mit data-key)
    "span",
})

# Pro Tag erlaubte Attribute. Alles, was nicht hier steht, wird von nh3 entfernt.
# Hinweis: ``rel`` an ``<a>`` wird NICHT explizit erlaubt — nh3 setzt es via
# ``link_rel="noopener noreferrer"`` automatisch (Default). Diese beiden Wege
# duerfen sich nicht ueberschneiden, sonst wirft nh3 einen ValueError.
_ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "a": {"href", "target", "title"},
    "span": {"class", "data-key"},
}

# Erlaubte URL-Schemata fuer ``a[href]``. Bewusst KEIN ``javascript:``, ``data:``
# oder ``file:``. ``http(s)``, ``mailto``, ``tel`` decken die realen Use-Cases
# im Cockpit (Telefon-Link in Footer, Mail-Link, externe Referenzen).
_ALLOWED_URL_SCHEMES: frozenset[str] = frozenset({
    "http", "https", "mailto", "tel",
})


def sanitize_template_html(content_html: str) -> str:
    """Filtert ``content_html`` gegen die Tiptap-Allowlist.

    Idempotent: zweimal aufgerufen liefert dasselbe Ergebnis wie einmal.
    Leerstring -> Leerstring (kein Crash auf None-aehnlichem Input).

    Beispiel
    --------
    >>> sanitize_template_html('<p>Hi<script>alert(1)</script></p>')
    '<p>Hi</p>'
    >>> sanitize_template_html('<a href="javascript:1">x</a>')
    '<a rel="noopener noreferrer">x</a>'
    >>> sanitize_template_html('<a href="https://example.com">x</a>')
    '<a href="https://example.com" rel="noopener noreferrer">x</a>'
    """
    if not content_html:
        return ""

    return nh3.clean(
        content_html,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRIBUTES,
        url_schemes=_ALLOWED_URL_SCHEMES,
        # link_rel="noopener noreferrer" ist nh3-Default; nh3 setzt das automatisch
        # auf alle <a>-Tags, falls nicht ueberschrieben.
        strip_comments=True,
    )


__all__: Iterable[str] = ("sanitize_template_html",)
