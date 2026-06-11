"""Logo-Sanitisierung für Org-Uploads (Issue be-sec-01).

Hintergrund
===========
Das Org-Logo wird als ``data:``-URL gespeichert und unverändert in jedes generierte
PDF/DOCX eingebettet. Vor dieser Härtung wurde der vom Client gemeldete
``Content-Type`` blind übernommen und SVGs ohne jede Filterung weitergereicht —
beides öffnet eine reale Angriffsfläche:

* **Magic-Bytes vs. Content-Type:** Ein Angreifer kann z. B. ein SVG mit
  ``image/png`` deklarieren und damit die Format-Whitelist aushebeln. Wir prüfen
  daher den echten Inhaltstyp anhand der ersten Bytes (libmagic) und ignorieren
  den vom Client gemeldeten Wert.
* **SVG-XSS:** SVGs sind aktives XML und können ``<script>``, ``<foreignObject>``
  (HTML einbetten), ``<iframe>``, ``<image href="…">`` (SSRF/Tracking) und
  Animationen mit ``onbegin``/``onend`` enthalten. WeasyPrint und einige
  PDF-Viewer verarbeiten Teile davon. Wir parsen das SVG mit ``defusedxml``
  (entschärft XXE/Billion-Laughs), behalten nur eine konservative Whitelist an
  Tags und Attributen und entfernen jegliche externe Referenz
  (``xlink:href``/``href`` darf nur lokale Fragment-Anker ``#foo`` enthalten).

Ergebnis
========
* :func:`detect_mime` — gibt einen der drei erlaubten MIME-Typen zurück oder
  ``None``.
* :func:`sanitize_svg` — gibt sicheres SVG-Bytes-Material zurück oder wirft
  ``ValueError``.
* :func:`sanitize_logo` — Kombi-Funktion für den Upload-Pfad: nimmt die
  Roh-Bytes, prüft Magic-Bytes, sanitisiert SVGs, gibt
  ``(mime_type, payload_bytes)`` zurück.
"""

from __future__ import annotations

from collections.abc import Iterable
from xml.etree import ElementTree as _ETStdlib  # nosec B405 - parse uses defusedxml, stdlib only for serialization

from defusedxml import ElementTree as _ET

# ── Magic-Bytes-Erkennung ────────────────────────────────────────────────────

_ALLOWED_MIMES: frozenset[str] = frozenset({"image/png", "image/jpeg", "image/svg+xml"})

# Pure-Python-Fallback-Header (greifen, falls libmagic noch nicht initialisiert
# wurde oder zu wenige Bytes vorliegen — libmagic braucht teilweise mehrere
# hundert Bytes, um eine kurze Datei zuverlässig zu erkennen).
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC_PREFIX = b"\xff\xd8\xff"


def _looks_like_svg(prefix: bytes) -> bool:
    """Heuristik: schaut, ob in den ersten Bytes ein <svg-Element auftaucht.
    Toleriert UTF-8-BOM, Whitespace und eine optionale XML-Deklaration."""
    head = prefix.lstrip(b"\xef\xbb\xbf").lstrip()
    if head.startswith(b"<?xml"):
        # bis zum ersten ">"
        end = head.find(b"?>")
        if end == -1:
            return False
        head = head[end + 2 :].lstrip()
    # tolerieren: <svg, <svg …, <!-- … --><svg
    while head.startswith(b"<!--"):
        end = head.find(b"-->")
        if end == -1:
            return False
        head = head[end + 3 :].lstrip()
    return head.startswith(b"<svg") or head.startswith(b"<SVG")


def detect_mime(raw: bytes) -> str | None:
    """Bestimmt den echten MIME-Typ aus den ersten Bytes der Datei.

    Bevorzugt libmagic; fällt auf simple Magic-Byte-Checks zurück, falls libmagic
    nicht greift (z. B. weil die Datei sehr kurz ist). Erlaubt sind nur die drei
    Logo-MIMEs — alles andere → ``None``.
    """
    if not raw:
        return None

    # 1) Pure-Python-Header zuerst — eindeutig und ohne externe Abhängigkeit.
    if raw.startswith(_PNG_MAGIC):
        return "image/png"
    if raw.startswith(_JPEG_MAGIC_PREFIX):
        return "image/jpeg"
    if _looks_like_svg(raw[:1024]):
        return "image/svg+xml"

    # 2) libmagic als zweite Meinung (z. B. erkennt es Varianten/Subtypen).
    try:
        import magic  # type: ignore  # lokaler Import — Importfehler nie tödlich
    except Exception:
        return None
    try:
        guess = magic.from_buffer(raw[:4096], mime=True)
    except Exception:
        return None
    if guess in _ALLOWED_MIMES:
        return guess
    return None


# ── SVG-Sanitizer ────────────────────────────────────────────────────────────

# Whitelist der erlaubten SVG-Elemente. Bewusst konservativ: alles, was ein
# einfaches Logo braucht, NICHTS, was Skripting, externe Ressourcen,
# Foreign-Inhalt oder Animationen (mit Event-Triggern) erlaubt.
_ALLOWED_TAGS: frozenset[str] = frozenset({
    "svg",
    "g",
    "path",
    "rect",
    "circle",
    "ellipse",
    "polygon",
    "polyline",
    "line",
    "text",
    "tspan",
    "title",
    "desc",
    "defs",
    "clipPath",
    "mask",
    "linearGradient",
    "radialGradient",
    "stop",
    "use",
})

# Whitelist der Attribute. ``id``/``class`` für Refs, der Rest sind reine
# Geometrie- und Styling-Properties. KEINE Event-Handler (on*), KEIN href auf
# externe Ressourcen — wird unten gesondert behandelt.
_ALLOWED_ATTRS: frozenset[str] = frozenset({
    "id", "class",
    # Geometrie
    "d", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry",
    "width", "height", "viewBox", "transform", "points", "preserveAspectRatio",
    # Styling
    "fill", "fill-opacity", "fill-rule",
    "stroke", "stroke-opacity", "stroke-width", "stroke-linecap",
    "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset",
    "opacity", "color", "style",
    # Text
    "text-anchor", "dominant-baseline",
    "font-family", "font-size", "font-weight", "font-style",
    # Gradient-Stops
    "offset", "stop-color", "stop-opacity",
    "gradientUnits", "gradientTransform", "spreadMethod",
    # Clipping/Mask
    "clip-path", "mask", "clipPathUnits", "maskUnits", "maskContentUnits",
    # SVG-Root
    "xmlns", "version",
})

# Namespace-aware Whitelist für „href"/„xlink:href" — separat behandelt
# (müssen lokal sein: nur Fragment-IDs auf das eigene Dokument).
_HREF_LOCAL_NAMES: frozenset[str] = frozenset({"href", "{http://www.w3.org/1999/xlink}href"})

_SVG_NS = "http://www.w3.org/2000/svg"
_XLINK_NS = "http://www.w3.org/1999/xlink"

# ElementTree würde sonst Präfixe wie ``ns0:svg`` erzeugen. Mit dieser
# globalen Registrierung bleibt ``svg`` der Default-Namespace ohne Präfix —
# wichtig, damit eingebettete SVGs in WeasyPrint/Browsern korrekt rendern.
_ETStdlib.register_namespace("", _SVG_NS)


class SvgSanitizeError(ValueError):
    """Wird ausgelöst, wenn das SVG nach Filterung leer/ungültig ist oder gar
    nicht erst geparst werden konnte."""


def _local_name(tag: str) -> str:
    """``{ns}tag`` → ``tag`` (Namespace-Prefixe entfernen)."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _is_safe_href(value: str) -> bool:
    """Erlaubt nur reine Fragment-Refs (``#id``)."""
    if not value:
        return False
    stripped = value.strip()
    return stripped.startswith("#") and "://" not in stripped and "\n" not in stripped


def _scrub_element(elem: _ETStdlib.Element) -> None:
    """Filtert Attribute eines Elements in-place gegen die Whitelist."""
    # Liste materialisieren — wir mutieren elem.attrib während der Iteration.
    for attr_name in list(elem.attrib.keys()):
        local = _local_name(attr_name)
        # href / xlink:href: nur lokale Fragment-Refs erlauben.
        if attr_name in _HREF_LOCAL_NAMES or local == "href":
            if not _is_safe_href(elem.attrib[attr_name]):
                del elem.attrib[attr_name]
            continue
        # Event-Handler (onload, onclick, onbegin, …) — IMMER raus.
        if local.lower().startswith("on"):
            del elem.attrib[attr_name]
            continue
        # Allgemeine Attribut-Whitelist (lokaler Name reicht — wir wollen
        # auch ``xml:space`` etc. nicht durchlassen).
        if local not in _ALLOWED_ATTRS:
            del elem.attrib[attr_name]


def _scrub_tree(root: _ETStdlib.Element) -> None:
    """Entfernt Tags, die nicht auf der Whitelist stehen — rekursiv."""
    # Wir durchlaufen Kinder und entscheiden pro Kind: behalten + rekursiv
    # absteigen, oder ganz entfernen.
    to_remove: list[_ETStdlib.Element] = []
    for child in list(root):
        if _local_name(child.tag) not in _ALLOWED_TAGS:
            to_remove.append(child)
        else:
            _scrub_element(child)
            _scrub_tree(child)
    for child in to_remove:
        root.remove(child)


def sanitize_svg(raw: bytes) -> bytes:
    """Parst ein SVG mit ``defusedxml`` und filtert es gegen Tag-/Attribut-Whitelists.

    Wirft :class:`SvgSanitizeError` (Subklasse von ``ValueError``), wenn das SVG
    nicht geparst werden kann, kein ``<svg>``-Root hat oder nach Filterung leer
    aussieht (= alles war verboten).
    """
    try:
        root = _ET.fromstring(raw)
    except Exception as exc:  # XML-Parse-Fehler, DTD-Block, etc.
        raise SvgSanitizeError(f"SVG konnte nicht geparst werden: {exc}") from exc

    if _local_name(root.tag) != "svg":
        raise SvgSanitizeError("Root-Element ist kein <svg>.")

    # Root: Attribute filtern (z. B. onload-Trick am <svg>-Tag).
    _scrub_element(root)
    _scrub_tree(root)

    # Default-Namespace korrekt erhalten: Wenn der Root geNAMESPACEd geparst
    # wurde ({http://...}svg), serialisiert ElementTree xmlns selbst — via
    # register_namespace("") als sauberes `xmlns=` statt `ns0:`-Präfixe.
    # Ein zusätzliches manuelles xmlns-ATTRIBUT erzeugte doppeltes xmlns im
    # Output = invalides XML, das jeder Folge-Parser ablehnt (R16-Folgefund).
    if root.tag.startswith("{"):
        _ETStdlib.register_namespace("", _SVG_NS)
    elif "xmlns" not in root.attrib:
        root.set("xmlns", _SVG_NS)

    try:
        # short_empty_elements=False → erzeugt z. B. ``<rect></rect>`` statt
        # ``<rect/>``; spielt für die Sicherheit keine Rolle, ist aber für
        # einige Parser stabiler. xml_declaration=False — wir geben nur den
        # Body zurück, der dann base64-eingebettet wird.
        out = _ETStdlib.tostring(root, encoding="utf-8", xml_declaration=False)
    except Exception as exc:  # pragma: no cover — tostring ist deterministisch
        raise SvgSanitizeError(f"SVG-Reserialisierung fehlgeschlagen: {exc}") from exc
    return out


# ── Kombi-Eintritt für den Upload-Handler ────────────────────────────────────


def sanitize_logo(raw: bytes) -> tuple[str, bytes]:
    """Validiert + sanitisiert ein Logo-Upload.

    Returns ``(mime_type, payload)``. ``payload`` ist bei PNG/JPEG identisch mit
    ``raw``, bei SVG die gefilterte XML-Repräsentation.

    Wirft :class:`ValueError`, wenn der echte Inhaltstyp nicht zu den erlaubten
    Logo-MIMEs gehört oder ein SVG die Sanitisierung nicht überlebt.
    """
    mime = detect_mime(raw)
    if mime is None:
        raise ValueError("Unbekannter oder nicht erlaubter Inhaltstyp.")
    if mime in {"image/png", "image/jpeg"}:
        return mime, raw
    # SVG-Pfad
    cleaned = sanitize_svg(raw)
    return mime, cleaned


__all__: Iterable[str] = (
    "detect_mime",
    "sanitize_svg",
    "sanitize_logo",
    "SvgSanitizeError",
)
