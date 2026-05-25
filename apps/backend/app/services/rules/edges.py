"""edges — deklarative FactEdge-Registry (P2 §6.1, 01-arch §3.2).

Statische ``fakt → wirkung``-Beziehungen: ein Fakt-Prädikat löst einen Effekt
auf einen Aspekt/ein Item aus (z. B. „AKI nicht angeboten → blende QB3.2 aus").
Ersetzt den hartcodierten `filter_tree_for_org` (AKI/pHKP) durch eine
review-/test-bare Liste. Reine Daten + ein reiner `predicate`-Evaluator.

WICHTIG: Codes kollidieren über Prüfteile → jede Kante trägt `pruefteil`
(None = beide). Targets werden in `inference`/`engine` gegen `catalog_codes`
validiert (AK 9).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FactEdge:
    when_fact: str            # fact_key, z. B. "leistung.aki"
    predicate: str            # "is_true"|"is_false"|"eq"|"gte"|"exists"
    arg: Any | None           # Vergleichswert (eq/gte), sonst None
    effect_kind: str          # "hide_aspect"|"set_item_status:nz"|"unlock_question"
                              #   |"answer_question"|"require_document"|"suggest_prozess"
    target: str               # aspect_code | item_code (Glob "QB2.5.*") | template_id | text
    reason: str               # menschenlesbare Begründung (Pflicht!)
    pruefteil: str | None = None   # None = beide; sonst "1a"/"1b" (Codes kollidieren!)


def eval_predicate(predicate: str, value: Any, arg: Any | None, *, present: bool) -> bool:
    """Wertet ein Edge-Prädikat gegen einen Fakt-Wert aus (reine Funktion).

    ``present`` = der fact_key war überhaupt gesetzt (für ``exists``/``is_*``).
    """
    if predicate == "exists":
        return present
    if predicate == "is_true":
        return bool(value) is True
    if predicate == "is_false":
        # „nicht angeboten" = explizit False ODER gar nicht gesetzt (konservativ
        # für Gating: ohne positive Angabe wird der Sonderfall ausgeblendet).
        return not bool(value)
    if predicate == "eq":
        return value == arg
    if predicate == "gte":
        try:
            return value is not None and value >= arg  # type: ignore[operator]
        except TypeError:
            return False
    raise ValueError(f"Unbekanntes Prädikat: {predicate!r}")


# ── Registry ──────────────────────────────────────────────────────────────────
# AKI/pHKP-Gating (war: checklist_repository.filter_tree_for_org). Nur 1a.
EDGES: list[FactEdge] = [
    FactEdge(
        "leistung.aki", "is_false", None, "hide_aspect", "QB3.2",
        reason="Außerklinische Intensivpflege wird nicht angeboten.",
        pruefteil="1a",
    ),
    FactEdge(
        "leistung.phkp", "is_false", None, "hide_aspect", "QB3.3",
        reason="Psychiatrische häusliche Krankenpflege wird nicht angeboten.",
        pruefteil="1a",
    ),
    FactEdge(
        "leistung.medikamentengabe", "is_false", None, "set_item_status:nz", "QB2.5.*",
        reason="Keine Medikamentengabe vereinbart → Items nicht zutreffend.",
        pruefteil="1a",
    ),
]
