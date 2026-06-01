"""Slot-Render-Service (Issue #267).

Faltet eigene Absatz-Inhalte in Standard-Template-HTML, indem ein einziger
Pass die Slot-Marker durch den jeweiligen Content ersetzt. Bewusst KEIN
Recursive-Render: wenn der eingesetzte Slot-Content selbst wieder einen
Slot-Marker enthielte (z.B. ``<!-- slot:foo -->``), bleibt der dort als
Literal stehen — er wird NICHT erneut interpretiert.

Damit ist ausgeschlossen, dass ein Tenant ueber eingeschmuggelten HTML-Content
fremde Slots ueberschreibt oder eine Render-Schleife ausloest.

Slot-Marker-Format
------------------
``<!-- slot:<slot_key> -->`` — HTML-Kommentar, vom Browser/PDF-Renderer
ignoriert, sodass auch der unbefuellte Template-Stand renderbar bleibt.

Whitelist
---------
``slot_key`` muss ``^[a-z0-9-]{1,40}$`` matchen. Wird vor jeder Schreib-
und Render-Operation erzwungen.
"""
from __future__ import annotations

import re
from collections.abc import Mapping

# Whitelist fuer slot_key. Bewusst eng: keine Punkte, kein Underscore, kein
# Slash — damit bleibt der Key aussagekraftig und CSS-/Attribut-tauglich.
_SLOT_KEY_RE = re.compile(r"^[a-z0-9-]{1,40}$")

# Marker-Pattern. Whitespace-tolerant zwischen `slot:` und Key sowie um den
# Kommentar, damit Editoren/Pretty-Printer den Marker nicht zerstoeren.
_MARKER_RE = re.compile(
    r"<!--\s*slot:\s*(?P<key>[a-z0-9-]{1,40})\s*-->",
    re.IGNORECASE,
)


def is_valid_slot_key(slot_key: str) -> bool:
    """True, wenn ``slot_key`` der Whitelist entspricht."""
    return bool(_SLOT_KEY_RE.match(slot_key or ""))


def render_template_with_slots(
    template_html: str,
    slots: Mapping[str, str],
) -> str:
    """Ersetzt Slot-Marker in ``template_html`` durch ``slots[key]``.

    Wichtig:
    * Single-Pass — kein Recursive-Render. Slot-Content, der selbst einen
      Marker enthaelt, bleibt unangetastet (kein Re-Interpret).
    * Unbekannte Slot-Keys im Template (kein Eintrag in ``slots``) werden
      durch einen leeren String ersetzt — der Marker verschwindet komplett
      aus dem Output, das Dokument bleibt sauber.
    * Slot-Keys ausserhalb der Whitelist matchen schon vom Marker-Pattern
      her nicht und bleiben als Literal stehen.

    Returns:
        Gerenderter HTML-String mit allen Marker-Stellen ersetzt.
    """
    if not template_html:
        return template_html

    # Slot-Lookup: nur whitelisted Keys werden beruecksichtigt — selbst wenn
    # der Aufrufer mehr reinreicht (defensiv).
    sanitized: dict[str, str] = {
        key: (value or "")
        for key, value in slots.items()
        if is_valid_slot_key(key)
    }

    def _replace(match: re.Match[str]) -> str:
        key = match.group("key").lower()
        # .get(key, "") — fehlender Slot wird zu leerer Stelle (kein Marker im
        # Output, kein Literal-Leak).
        return sanitized.get(key, "")

    # ``re.sub`` ersetzt jeden Match unabhaengig — der Ersatz-Text wird NICHT
    # erneut nach Markern durchsucht. Genau das wollen wir (kein Recursive).
    return _MARKER_RE.sub(_replace, template_html)


def find_slot_keys(template_html: str) -> list[str]:
    """Liefert die Reihenfolge der im Template vorhandenen Slot-Keys (dedup).

    Praktisch fuer ein UI, das dem Nutzer die ausfuellbaren Slots anbietet.
    """
    seen: list[str] = []
    seen_set: set[str] = set()
    for m in _MARKER_RE.finditer(template_html or ""):
        key = m.group("key").lower()
        if key not in seen_set:
            seen.append(key)
            seen_set.add(key)
    return seen
