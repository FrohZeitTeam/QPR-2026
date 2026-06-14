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
    # Dokument-Struktur der Generator-Vorlagen (Abschnitte, Hinweis-Boxen).
    # Ohne diese Tags lief ``template_start_html`` zu Textbrei zusammen.
    "div", "section",
    # Tabellen — Kern fast aller Nachweis-Vorlagen (BtM-Bestandsblatt,
    # Medikamentenplan, Leistungsnachweise). Ohne sie kollabieren Zellen
    # zu zusammenhanglosem Fliesstext.
    "table", "caption", "colgroup", "col",
    "thead", "tbody", "tfoot", "tr", "th", "td",
    # Inline
    "strong", "em", "br",
    # Links
    "a",
    # Variablen-Chips (Issue #265 — Tiptap-Node mit data-key)
    "span",
})

# CSS-Properties, die in ``style`` ueberleben duerfen — reine Layout-Angaben
# (Spaltenbreiten, Ausrichtung) aus den Vorlagen. Bewusst KEINE Properties mit
# ``url()``/``image`` (background, content, …) → kein CSS-Exfil-Vektor.
_ALLOWED_STYLE_PROPERTIES: frozenset[str] = frozenset({
    "width", "min-width", "max-width", "height",
    "text-align", "vertical-align",
    "font-size", "font-weight",
})

# ``class`` ist als Styling-Hook (base.css: qpr-table, doc-meta__placeholder,
# hint-box …) inert — kein Injektionsvektor — und darf an allen Struktur-Tags
# stehen. ``style`` wird zusaetzlich ueber ``filter_style_properties`` gefiltert.
_STRUCT_ATTRS = {"class", "style"}
_ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "a": {"href", "target", "title", "class"},
    "span": {"class", "data-key", "style"},
    "div": _STRUCT_ATTRS,
    "section": _STRUCT_ATTRS,
    "p": _STRUCT_ATTRS,
    "ul": {"class"}, "ol": {"class"}, "li": {"class"},
    "h1": {"class"}, "h2": {"class"}, "h3": {"class"},
    "h4": {"class"}, "h5": {"class"}, "h6": {"class"},
    "table": _STRUCT_ATTRS, "colgroup": {"class"}, "col": {"class", "style"},
    "thead": {"class"}, "tbody": {"class"}, "tfoot": {"class"}, "tr": {"class"},
    "th": {"class", "style", "colspan", "rowspan", "scope"},
    "td": {"class", "style", "colspan", "rowspan"},
    "caption": {"class"},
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
        # ``style`` ist oben nur an Layout-Tags erlaubt UND wird hier zusaetzlich
        # auf eine Property-Allowlist reduziert — alles andere (background:url,
        # position, …) faellt raus. Kein CSS-Exfil/Overlay-Vektor.
        filter_style_properties=set(_ALLOWED_STYLE_PROPERTIES),
        # link_rel="noopener noreferrer" ist nh3-Default; nh3 setzt das automatisch
        # auf alle <a>-Tags, falls nicht ueberschrieben.
        strip_comments=True,
    )


__all__: Iterable[str] = ("sanitize_template_html",)
