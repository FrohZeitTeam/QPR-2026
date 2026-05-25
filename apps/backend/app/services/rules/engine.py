"""engine — rules_engine.evaluate (P2 §6.5, 01-arch §3.3).

Wertet EDGES + INFERENCE_RULES gegen ``Facts`` aus und sammelt Derivations mit
Begründung. FESTE Auswertungsreihenfolge macht das Ergebnis
reihenfolge-UNABHÄNGIG (AK 11):

    1. hide_aspect / leistung_relevanz        (WELCHE Items zählen)
    2. set_item_status:nz / answer_question   (frage_frage)
    3. staff_quali / event_nachweis / doc_belegt (Signal-/Beleg-Beiträge)
    4. require_document / suggest_prozess      (To-do-Beiträge)

Konfliktlösung deterministisch: explizit > inferiert > default; bei Signal-Konflikt
gewinnt das STRENGSTE (max _RANK). Reine Funktionen, kein DB/IO.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from typing import Any

from app.services.rules import catalog_codes
from app.services.rules.edges import EDGES, FactEdge, eval_predicate
from app.services.rules.inference import INFERENCE_RULES, Derivation, InferenceRule

# Signal-Strenge (Spiegel von readiness_engine._RANK; ohne Import-Zyklus).
_RANK = {"stark": 1, "teil": 2, "offen": 3}


@dataclass
class Catalog:
    """Schlanke Sicht auf den Katalog für die Regel-Auswertung.

    ``aspect_codes`` / ``item_codes`` listen die im Baum vorhandenen Codes (für
    Glob-Auflösung von Targets wie ``QB2.5.*``). ``pruefteil`` trennt kollidierende
    Codes (1a≠1b).
    """

    pruefteil: str
    aspect_codes: tuple[str, ...] = ()
    item_codes: tuple[str, ...] = ()

    @classmethod
    def from_tree(cls, tree: list, pruefteil: str) -> "Catalog":
        aspects: list[str] = []
        items: list[str] = []
        for aspect in tree or []:
            code = getattr(aspect, "aspect_code", None)
            if code:
                aspects.append(code)
            for item in getattr(aspect, "_items", []) or []:
                ic = getattr(item, "item_code", None)
                if ic:
                    items.append(ic)
        return cls(pruefteil=pruefteil, aspect_codes=tuple(aspects), item_codes=tuple(items))

    def match_items(self, glob: str) -> list[str]:
        """Item-Codes des Katalogs, die einem Glob-Target entsprechen."""
        if "*" in glob:
            return [c for c in self.item_codes if fnmatch.fnmatchcase(c, glob)]
        return [c for c in self.item_codes if c == glob]


@dataclass
class RuleResult:
    """Indexierte Derivations + Gating-Ergebnisse (für derive() in O(1) je Item)."""

    pruefteil: str
    # Gating (Stufe 1+2): nicht-relevante Aspekte/Items.
    hidden_aspects: set[str] = field(default_factory=set)
    nz_items: set[str] = field(default_factory=set)
    # Signal-/Beleg-Overrides je item_code.
    signal_overrides: dict[str, str] = field(default_factory=dict)
    belegt_items: set[str] = field(default_factory=set)
    # To-do-Beiträge (require_document/suggest_prozess) je item_code.
    todo_actions: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    # Begründungen je target (für Transparenz, AK 8).
    reasons: dict[str, str] = field(default_factory=dict)
    # Alle gesammelten Derivations (Audit/Debug + materializable-Filter).
    derivations: list[Derivation] = field(default_factory=list)

    def reason_for(self, target: str) -> str | None:
        return self.reasons.get(target)

    def materializable(self) -> list[dict]:
        """Materialisierbare Derivations als Liste für apply_derived_facts."""
        return [
            {"fact_key": d.target, "value": d.value, "reason": d.reason}
            for d in self.derivations if d.materializable
        ]


def _edge_applies(edge: FactEdge, pruefteil: str) -> bool:
    return edge.pruefteil is None or edge.pruefteil == pruefteil


def _rule_applies(rule: InferenceRule, pruefteil: str) -> bool:
    return rule.pruefteil is None or rule.pruefteil == pruefteil


def _eval_edge(edge: FactEdge, facts: Any) -> bool:
    value = facts.get(edge.when_fact)
    present = facts.has(edge.when_fact)
    return eval_predicate(edge.predicate, value, edge.arg, present=present)


def evaluate(facts: Any, catalog: Catalog, *, pruefteil: str) -> RuleResult:
    """Wertet alle Kanten/Regeln in fester Stufen-Reihenfolge aus (§6.5)."""
    result = RuleResult(pruefteil=pruefteil)

    # Stufe 1+2: EDGES (Gating). hide_aspect/leistung_relevanz zuerst, dann nz.
    active_edges = [e for e in EDGES if _edge_applies(e, pruefteil)]
    for edge in active_edges:
        if edge.effect_kind != "hide_aspect":
            continue
        if _eval_edge(edge, facts):
            result.hidden_aspects.add(edge.target)
            result.reasons[edge.target] = edge.reason

    for edge in active_edges:
        if edge.effect_kind != "set_item_status:nz":
            continue
        if _eval_edge(edge, facts):
            for code in catalog.match_items(edge.target):
                result.nz_items.add(code)
                result.reasons.setdefault(code, edge.reason)

    # require_document/suggest_prozess (Stufe 4) aus EDGES.
    for edge in active_edges:
        if edge.effect_kind not in ("require_document", "suggest_prozess"):
            continue
        if _eval_edge(edge, facts):
            kind = "dokument" if edge.effect_kind == "require_document" else "prozess"
            for code in catalog.match_items(edge.target) or [edge.target]:
                result.todo_actions.setdefault(code, []).append((kind, edge.target))
                result.reasons.setdefault(code, edge.reason)

    # Stufe 3: INFERENCE_RULES. Derivations sammeln, strengstes Signal gewinnt.
    active_rules = [r for r in INFERENCE_RULES if _rule_applies(r, pruefteil)]
    derivations: list[Derivation] = []
    for rule in active_rules:
        derivations.extend(rule.evaluate(facts, catalog) or [])

    # Deterministisch nach (target, source_rule) sortieren → reihenfolge-unabhängig.
    derivations.sort(key=lambda d: (d.target, d.source_rule, str(d.value)))
    result.derivations = derivations

    for d in derivations:
        if d.kind == "signal":
            prev = result.signal_overrides.get(d.target)
            # strengstes Signal gewinnt (Konfliktlösung §6.5).
            if prev is None or _RANK.get(d.value, 0) > _RANK.get(prev, 0):
                result.signal_overrides[d.target] = d.value  # type: ignore[assignment]
                result.reasons[d.target] = d.reason
        elif d.kind == "belegt":
            result.belegt_items.add(d.target)
            result.reasons.setdefault(d.target, d.reason)
        elif d.kind == "status_nz":
            result.nz_items.add(d.target)
            result.reasons.setdefault(d.target, d.reason)
        elif d.kind in ("require_document", "suggest_prozess"):
            kind = "dokument" if d.kind == "require_document" else "prozess"
            result.todo_actions.setdefault(d.target, []).append((kind, str(d.value)))
            result.reasons.setdefault(d.target, d.reason)

    return result


# ── Validierung (CI-Gate, AK 9/10) ────────────────────────────────────────────


def referenced_codes() -> list[tuple[str, str]]:
    """Alle in EDGES + INFERENCE_RULES referenzierten (pruefteil, code)-Paare.

    pruefteil=None wird zu BEIDEN Prüfteilen expandiert (Code muss in beiden
    auflösbar sein, sofern er in beiden existiert — sonst auf den jeweils gültigen).
    """
    out: list[tuple[str, str]] = []
    for edge in EDGES:
        pts = [edge.pruefteil] if edge.pruefteil else [catalog_codes.PRUEFTEIL_1A, catalog_codes.PRUEFTEIL_1B]
        for pt in pts:
            out.append((pt, edge.target))
    for rule in INFERENCE_RULES:
        # Wildcard-Sammelregeln (QB*) sind kein konkreter Code → überspringen.
        for code in rule.applies_to:
            if code == "QB*":
                continue
            pts = [rule.pruefteil] if rule.pruefteil else [catalog_codes.PRUEFTEIL_1A, catalog_codes.PRUEFTEIL_1B]
            for pt in pts:
                out.append((pt, code))
    return out


def referenced_template_ids() -> set[str]:
    """Alle in EDGES referenzierten dokument:-Templates (für REGISTRY-Validierung)."""
    ids: set[str] = set()
    for edge in EDGES:
        if edge.effect_kind == "require_document":
            ids.add(edge.target)
    return ids
