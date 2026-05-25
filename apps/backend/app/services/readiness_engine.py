"""readiness_engine — reine Bereitschafts-Ableitung (Redesign AP1, Engine-Kern).

Vereinheitlicht die alte A/B/C/D-/ja-nein-/freitext-Welt und die neue
intake-Options-Welt auf EINE Signal-Skala und leitet daraus die QB-Bereitschaft
(Ampel) ab — OBJEKTIV (das System wertet, nicht der Nutzer).

Signal-Skala (löst intern A/B/C/D als Wertung ab):
    stark  → erfüllt/Stärke            → Ampel grün
    teil   → teilweise/im Aufbau       → Ampel gelb
    offen  → Lücke/Handlungsbedarf     → Ampel rot
    nz     → nicht zutreffend/neutral  → Ampel grau (NIE Lücke)

Kernprinzipien (Experten-Review bestätigt):
- **Nicht-bewertbare Bereiche** (QB4 „beschreibend/beratend") liefern IMMER `nz`
  — nie eine Note, nie eine Lücke. (`scorable=False`)
- **Unbeantwortet** bei bewertbaren Items → `offen` (echte Lücke);
  bei nicht-bewertbaren → `nz` (kein Selbstvorwurf, keine Schein-Lücke).
- **D** (eingetretene Gefährdung) ist `offen` + `severe` (MD-K.O.-Kriterium).

Diese Funktionen sind PUR und unit-testbar. Die Verdrahtung in den Live-Pfad
(Ablösung von readiness_service.compute_scores) erfolgt in einem späteren AP.
"""

from __future__ import annotations

from dataclasses import dataclass

# ── Signal-Skala ────────────────────────────────────────────────────────────
STARK = "stark"
TEIL = "teil"
OFFEN = "offen"
NZ = "nz"

_VALID_SIGNALS = (STARK, TEIL, OFFEN, NZ)

# „Strenge"-Rang für Aggregation (höher = handlungsbedürftiger). nz liegt außerhalb
# der Wertung (neutral) und wird bei der Aggregation übersprungen, solange es eine
# gewertete Option gibt.
_RANK = {STARK: 1, TEIL: 2, OFFEN: 3}

_SIGNAL_TO_AMPEL = {STARK: "gruen", TEIL: "gelb", OFFEN: "rot", NZ: "grau"}

# Legacy-Status → Signal (vereinheitlicht alte Antworten mit der neuen Skala).
_LEGACY_STARK = {"A", "ja", "erfuellt"}
_LEGACY_TEIL = {"B", "teilweise"}
_LEGACY_OFFEN = {"C", "D", "nein", "offen"}
_LEGACY_NZ = {"entfaellt", "tnz", "nicht_zutreffend"}


def signal_to_ampel(signal: str) -> str:
    """Signal → Ampelfarbe (gruen/gelb/rot/grau)."""
    return _SIGNAL_TO_AMPEL.get(signal, "grau")


def is_severe_legacy(status: str | None) -> bool:
    """D = eingetretene Gefährdung → in der echten MD-Prüfung K.O.-Kriterium."""
    return status == "D"


def legacy_to_signal(status: str | None, *, scorable: bool = True) -> str:
    """Bildet einen Alt-Status auf die Signal-Skala ab.

    scorable=False (z. B. QB4 beschreibend) → IMMER ``nz`` (nie Note/Lücke).
    Unbeantwortet (status=None) → ``offen`` wenn bewertbar, sonst ``nz``.
    """
    if not scorable:
        return NZ
    if status is None:
        return OFFEN
    if status in _LEGACY_STARK:
        return STARK
    if status in _LEGACY_TEIL:
        return TEIL
    if status in _LEGACY_OFFEN:
        return OFFEN
    if status in _LEGACY_NZ:
        return NZ
    # Unbekannter/Alt-Wert → konservativ als Lücke behandeln.
    return OFFEN


# Signal → Legacy-Status je Bewertungstyp. Brücke für den künftigen „Cutover",
# bei dem die Intake-Antwort den bestehenden A/B/C/D-Score speist (write-through).
# NOCH NICHT im Live-Pfad verdrahtet — erst nach fachlicher Abnahme der Inhalte
# UND dieser Abbildung. Bewusst konservativ: teilweise/offen werten nie als
# „voll erfüllt" hoch.
_SIGNAL_TO_LEGACY: dict[str, dict[str, str]] = {
    "ABCD": {STARK: "A", TEIL: "B", OFFEN: "C", NZ: "entfaellt"},
    # binär kennt kein „teilweise": teil & offen → nein (nicht zu „ja" hochwerten).
    "binaer": {STARK: "ja", TEIL: "nein", OFFEN: "nein", NZ: "tnz"},
    # freitext ist beschreibend (nicht bewertbar) — Abbildung nur der Vollständigkeit halber.
    "freitext": {STARK: "erfuellt", TEIL: "erfuellt", OFFEN: "offen", NZ: "entfaellt"},
}


def signal_to_legacy_status(signal: str, bewertungstyp: str = "ABCD") -> str:
    """Bildet ein Signal auf einen Legacy-Status des jeweiligen Bewertungstyps ab.

    Für den späteren write-through (Intake-Antwort → readiness_answer-Status), damit
    der bestehende Score kohärent bleibt. Unbekannter Typ → ABCD. Reine Funktion.
    """
    table = _SIGNAL_TO_LEGACY.get(bewertungstyp, _SIGNAL_TO_LEGACY["ABCD"])
    return table.get(signal, "offen")


def aggregate_signals(signals: list[str]) -> str:
    """Aggregiert mehrere Options-/Fragen-Signale zu EINEM (strengstes gewinnt).

    nz wird übersprungen, solange es ≥1 gewertetes Signal gibt; sind ALLE nz
    (oder leer) → nz.
    """
    scored = [s for s in signals if s in _RANK]
    if not scored:
        return NZ
    return max(scored, key=lambda s: _RANK[s])


@dataclass(frozen=True)
class ItemReadiness:
    """Normalisiertes Bereitschafts-Zwischenformat je Item (Quelle egal)."""

    signal: str
    severe: bool = False
    scorable: bool = True

    @property
    def is_gap(self) -> bool:
        # Lücke = offen UND bewertbar. nz/teil/stark sind nie Lücke;
        # nicht-bewertbare Items (QB4) sind NIE eine Lücke.
        return self.scorable and self.signal == OFFEN


def item_from_legacy(status: str | None, *, scorable: bool = True) -> ItemReadiness:
    """ItemReadiness aus einem Legacy-Status (Brücke für nicht-migrierte Items)."""
    return ItemReadiness(
        signal=legacy_to_signal(status, scorable=scorable),
        severe=scorable and is_severe_legacy(status),
        scorable=scorable,
    )


def item_from_options(option_signals: list[str], *, scorable: bool = True) -> ItemReadiness:
    """ItemReadiness aus den Signalen der gewählten intake-Optionen.

    scorable=False → neutral (nz). Sonst Aggregat (strengstes Signal).
    """
    if not scorable:
        return ItemReadiness(signal=NZ, scorable=False)
    return ItemReadiness(signal=aggregate_signals(option_signals), scorable=True)


def qb_ampel(items: list[ItemReadiness]) -> str:
    """Bereitschafts-Ampel eines QB aus seinen Item-Signalen.

    Nur bewertbare Items zählen. rot, falls ≥1 offen; sonst gelb falls ≥1 teil;
    sonst gruen falls ≥1 stark; sonst grau (alles nz / nichts bewertbar).
    """
    scored = [it.signal for it in items if it.scorable and it.signal in _RANK]
    if not scored:
        return "grau"
    if OFFEN in scored:
        return "rot"
    if TEIL in scored:
        return "gelb"
    return "gruen"


# ── Ableitung: Stärken + Maßnahmenplan (AP7-Ausgabe, „Note → To-dos") ─────────

@dataclass(frozen=True)
class ItemAction:
    """Folge-Aktion einer gewählten Option (dokument/prozess/nachweis)."""

    kind: str
    target: str


@dataclass(frozen=True)
class DerivedItem:
    """Ein Item mit abgeleitetem Signal + (bei Lücken) den auslösbaren Aktionen."""

    item_code: str
    qb_key: str
    readiness: ItemReadiness
    text: str = ""
    actions: tuple[ItemAction, ...] = ()
    # P2: bewertbar, aber (noch) unbeantwortet — neutral für die Ampel (#32),
    # aber im Maßnahmenplan als „noch offen" geführt (build_gaps-Parität).
    unanswered: bool = False


@dataclass(frozen=True)
class Massnahme:
    item_code: str
    qb_key: str
    text: str
    prioritaet: int  # 0 = D/severe, 1 = offen, 2 = teil (B)
    actions: tuple[ItemAction, ...]


@dataclass(frozen=True)
class StaerkeItem:
    """Stärke mit lesbarem Item-Text und QB-Zuordnung (#37)."""
    item_code: str
    qb_key: str
    text: str


@dataclass
class ReadinessResult:
    qb_ampeln: dict[str, str]
    overall_ampel: str
    overall_ampel_reason: str      # Erklärung: warum overall_ampel = schlechtester QB (#71)
    massnahmen: list[Massnahme]    # geordnet: severe → offen → teil
    staerken: list[StaerkeItem]    # Items mit Signal „stark" (item_code + text + qb_key) (#37)
    # P2-additive Felder (Katalog-Form von derive()); bei der Item-Form None.
    readiness: dict | None = None   # §5.1 — QB-Kacheln + Stränge + gesamt
    rule_result: object | None = None  # RuleResult (Audit/Debug, To-do-Index)


def _overall_ampel(qb_ampeln: dict[str, str]) -> str:
    vals = set(qb_ampeln.values())
    if "rot" in vals:
        return "rot"
    if "gelb" in vals:
        return "gelb"
    if "gruen" in vals:
        return "gruen"
    return "grau"


def _overall_ampel_reason(qb_ampeln: dict[str, str], overall: str) -> str:
    """Erklärtext warum die Overall-Ampel diesen Wert hat (#71).

    Nennt den schwersten QB — damit ist der Ampelwert nachvollziehbar
    auch wenn der Bearbeitungsstand-Score hoch ist.
    """
    if overall == "grau":
        return "Noch keine Prüfbereiche bewertet."
    if overall == "gruen":
        return "Alle Prüfbereiche sind bereit."
    worst_qbs = [qb for qb, a in qb_ampeln.items() if a == overall]
    worst_qbs.sort()
    qb_list = ", ".join(worst_qbs)
    label = {"rot": "Handlungsbedarf", "gelb": "in Arbeit"}.get(overall, overall)
    return (
        f"Gesamtampel {overall} wegen {label} in: {qb_list}. "
        "Der Bearbeitungsstand misst Vollständigkeit, die Ampel den schwersten Befund."
    )


def derive(*args, **kwargs):
    """Bereitschafts-Ableitung — reine Funktion (schreibt NICHTS).

    Zwei aufrufkompatible Formen (P2 §6.7, rückwärtskompatibel):

    1. **Item-Form (Bestand):** ``derive(items: list[DerivedItem]) -> ReadinessResult``
       — die vorhandene Signalschicht (von intake_service genutzt, Bestands-Tests).
    2. **Katalog-Form (P2):** ``derive(catalog_tree, facts, intake_by_item,
       legacy_by_item, *, pruefteil) -> ReadinessResult`` — orchestriert Facts +
       Regel-Registry + Intake/Legacy zu DerivedItems und ruft Form 1.

    Die Dispatch-Unterscheidung ist eindeutig (eine Liste vs. vier Positionsargumente
    + pruefteil-Keyword), bricht keine Bestands-Signatur und hält die Engine pur.
    """
    if len(args) == 1 and not kwargs and isinstance(args[0], list):
        return _derive_items(args[0])
    return _derive_from_catalog(*args, **kwargs)


def _derive_items(items: list[DerivedItem]) -> ReadinessResult:
    """Leitet aus den Items die QB-Bereitschaft + einen Maßnahmenplan ab.

    Kein „Note"-Denken: Stärken (signal=stark) werden ausgewiesen, Lücken
    (offen/teil) werden zu priorisierten Maßnahmen mit Ein-Klick-Aktionen
    (Dokument/Prozess/Nachweis). severe (D) zuerst.
    """
    by_qb: dict[str, list[ItemReadiness]] = {}
    for it in items:
        by_qb.setdefault(it.qb_key, []).append(it.readiness)
    qb_ampeln = {qb: qb_ampel(rs) for qb, rs in by_qb.items()}

    massnahmen: list[Massnahme] = []
    staerken: list[StaerkeItem] = []
    for it in items:
        r = it.readiness
        if not r.scorable:
            continue
        if r.signal == STARK:
            staerken.append(StaerkeItem(item_code=it.item_code, qb_key=it.qb_key, text=it.text))
        elif r.signal == OFFEN:
            massnahmen.append(Massnahme(it.item_code, it.qb_key, it.text,
                                        0 if r.severe else 1, it.actions))
        elif r.signal == TEIL:
            massnahmen.append(Massnahme(it.item_code, it.qb_key, it.text, 2, it.actions))

    massnahmen.sort(key=lambda m: (m.prioritaet, m.qb_key, m.item_code))
    overall = _overall_ampel(qb_ampeln)
    return ReadinessResult(
        qb_ampeln=qb_ampeln,
        overall_ampel=overall,
        overall_ampel_reason=_overall_ampel_reason(qb_ampeln, overall),
        massnahmen=massnahmen,
        staerken=staerken,
    )


# ══════════════════════════════════════════════════════════════════════════════
# P2 — Regel-/Ableitungs-Engine (Facts + Registry → Bereitschaft + Maßnahmenplan)
# ══════════════════════════════════════════════════════════════════════════════
#
# Diese Schicht verdrahtet die deklarative Regel-Registry (app.services.rules) mit
# der oben definierten reinen Signalschicht. ``item_signal`` ist die Signalquelle
# je Item; ``derive(catalog_tree, facts, …)`` (Katalog-Form) orchestriert sie zu
# einem ReadinessResult + einer reicheren ``readiness``/``straenge``-Struktur;
# ``build_action_plan`` produziert den handlungsorientierten Maßnahmenplan.

from typing import Any, Iterable  # noqa: E402

from app.services.rules import engine as rules_engine  # noqa: E402  (Re-Export §6)
from app.services.rules.engine import Catalog, RuleResult  # noqa: E402


@dataclass(frozen=True)
class IntakeQuestionAnswer:
    """Quellen-agnostisches Antwort-Zwischenformat (P2 §6.3, von P4 normalisiert)."""

    question_key: str
    input_kind: str                  # single|multi|scale|freetext_struct
    option_signals: tuple[str, ...]  # Signale der GEWÄHLTEN Optionen (roh)
    freetext_present: bool = False
    chosen_actions: tuple[tuple[str, str], ...] = ()   # (kind, target) je gewählter Option


# Strang-Zuordnung der QBs (Querschnitt-Befund 4): Ergebnis-/Schutz-/QM-Strang
# getrennt halten, damit z. B. ein QM-Befund die Ergebnis-Ampel nicht „rettet".
# 1a: Ergebnis=QB1–3, Schutz=QB4 (Gewaltschutz/Beratung), QM=QB5.
# 1b: Ergebnis=QB1,  Schutz=QB2 (Gewaltschutz), QM=QB3.
_STRANG_1A = {"QB1": "ergebnis", "QB2": "ergebnis", "QB3": "ergebnis",
              "QB4": "schutz", "QB5": "qm"}
_STRANG_1B = {"QB1": "ergebnis", "QB2": "schutz", "QB3": "qm"}


def _strang_map(pruefteil: str) -> dict[str, str]:
    return _STRANG_1B if pruefteil == "1b" else _STRANG_1A


def _aggregate_intake(answers: Iterable[IntakeQuestionAnswer], *, scorable: bool) -> str:
    """Aggregiert die Antworten EINES Items zu einem Signal (P2 §6.4/§6.5).

    - single/scale: Signal der gewählten Option.
    - multi: strengstes Signal (aggregate_signals; nz nur wenn ausschließlich nz).
    - freetext_struct: ``stark`` wenn eine Struktur-Option ``stark`` gewählt wurde,
      sonst ``teil`` bei vorhandenem Freitext, sonst ``offen``.
    - Mehrere Fragen je Item: strengstes Signal über alle.
    nicht-bewertbar (scorable=False) → immer NZ (QB4 nie Lücke).
    """
    if not scorable:
        return NZ
    per_question: list[str] = []
    for a in answers:
        if a.input_kind == "freetext_struct":
            if STARK in a.option_signals:
                per_question.append(STARK)
            elif a.freetext_present:
                per_question.append(TEIL)
            else:
                per_question.append(OFFEN)
        else:
            sig = aggregate_signals(list(a.option_signals))
            # Eine beantwortete single/scale/multi-Frage ohne gewertete Option,
            # aber mit Freitext → teil (Beleg vorhanden, aber nicht eingestuft).
            if sig == NZ and a.freetext_present:
                sig = TEIL
            per_question.append(sig)
    return aggregate_signals(per_question)


def item_signal(
    item_code: str,
    qb_key: str,
    *,
    intake_answers: list[IntakeQuestionAnswer] | None,
    legacy_status: str | None,
    scorable: bool,
    rule_result: RuleResult | None = None,
) -> ItemReadiness:
    """Bestes verfügbares Signal eines Items in fester Priorität (P2 §6.4).

    1) Regel-Override (staff_quali / set_item_status:nz)  — höchste Prio
    2) intake_answers  → Aggregat (§6.5)
    3) legacy_status   → legacy_to_signal
    4) keine Antwort   → OFFEN (bewertbar) / NZ (nicht bewertbar)
    + ``belegt``-Anhebung (§6.6). scorable=False → IMMER NZ (nie Lücke).
    """
    if not scorable:
        return ItemReadiness(signal=NZ, scorable=False)

    rr = rule_result

    # (1a) hartes nz aus EDGES / Regeln (Leistung nicht angeboten o. Ä.).
    if rr is not None and item_code in rr.nz_items:
        return ItemReadiness(signal=NZ, scorable=False)

    # (1b) Signal-Override aus einer InferenceRule (z. B. staff_quali).
    if rr is not None and item_code in rr.signal_overrides:
        sig = rr.signal_overrides[item_code]
        return ItemReadiness(signal=sig, severe=False, scorable=True)

    # (2) Intake-Antworten.
    if intake_answers:
        sig = _aggregate_intake(intake_answers, scorable=True)
        severe = False
    # (3) Legacy-Status.
    elif legacy_status is not None:
        sig = legacy_to_signal(legacy_status, scorable=True)
        severe = is_severe_legacy(legacy_status)
    # (4) keine Antwort → NEUTRAL (nz) für die Ampel. Kanonisch zu compute_scores
    #     (#32): unbeantwortet ist KEINE Lücke für die QB-Ampel (Parity-Gate AK 3).
    #     Unbeantwortet wird im Maßnahmenplan separat als „noch offen" geführt
    #     (build_action_plan), nicht über das Ampel-Signal.
    else:
        sig = NZ
        severe = False

    # (belegt) freigegebenes Dokument ist der Nachweis → hebt teil/offen und das
    # (noch) unbeantwortete (NZ) Item auf „erledigt" (stark). Ein durch Gating
    # gesetztes nz wurde oben bereits abgefangen (early return), daher ist NZ hier
    # immer „unbeantwortet".
    if rr is not None and item_code in rr.belegt_items and sig in (TEIL, OFFEN, NZ):
        sig = STARK
        severe = False

    return ItemReadiness(signal=sig, severe=severe, scorable=True)


# ── Maßnahmenplan-Strukturen (P2 §5.2/§6.7) ───────────────────────────────────

@dataclass(frozen=True)
class PlanTodo:
    item_code: str
    qb_key: str
    titel: str
    warum: str                       # reason (Transparenz, AK 8)
    aktion: tuple[str, str] | None   # (typ, target) — z. B. ("dokument","risikoassessment_bogen")
    prioritaet: int                  # 0 severe, 1 offen, 2 teil
    severe: bool = False


@dataclass(frozen=True)
class PlanStaerke:
    item_code: str
    qb_key: str
    titel: str
    beleg_kind: str | None = None    # "dokument" wenn belegt, sonst None


@dataclass(frozen=True)
class ActionPlan:
    staerken: list[PlanStaerke]
    todos_by_qb: dict[str, list[PlanTodo]]
    total_todos: int


def _scorable_for_typ(typ: str) -> bool:
    """freitext (QB4/1a, QB2/1b) ist beschreibend → nicht bewertbar (nie Lücke)."""
    return (typ or "ABCD") != "freitext"


def _iter_catalog(catalog_tree: list):
    """Yield (aspect, item, qb_key, scorable, text, item_code)."""
    for aspect in catalog_tree or []:
        typ = getattr(aspect, "bewertungstyp", "ABCD") or "ABCD"
        scorable = _scorable_for_typ(typ)
        qb_key = getattr(aspect, "qb_key", "")
        aspect_code = getattr(aspect, "aspect_code", "")
        for item in getattr(aspect, "_items", []) or []:
            yield (aspect, item, qb_key, aspect_code, scorable,
                   getattr(item, "text", ""), getattr(item, "item_code", ""))


def _build_derived_items(
    catalog_tree: list,
    rule_result: RuleResult,
    intake_by_item: dict[int, list[IntakeQuestionAnswer]] | None,
    legacy_by_item: dict[int, str | None] | None,
) -> list[DerivedItem]:
    """Je relevantem Item ein DerivedItem (Gating + item_signal + Aktionen)."""
    intake_by_item = intake_by_item or {}
    legacy_by_item = legacy_by_item or {}
    out: list[DerivedItem] = []
    for aspect, item, qb_key, aspect_code, scorable, text, item_code in _iter_catalog(catalog_tree):
        # Stufe 1 (Gating): ausgeblendeter Aspekt → Item zählt nicht (überspringen).
        if aspect_code in rule_result.hidden_aspects:
            continue
        item_intake = intake_by_item.get(item.id)
        item_legacy = legacy_by_item.get(item.id)
        readiness = item_signal(
            item_code, qb_key,
            intake_answers=item_intake,
            legacy_status=item_legacy,
            scorable=scorable,
            rule_result=rule_result,
        )
        # bewertbar + keine Antwort + kein nz/belegt-Override → „noch offen".
        unanswered = (
            scorable
            and not item_intake
            and item_legacy is None
            and item_code not in rule_result.nz_items
            and item_code not in rule_result.belegt_items
            and item_code not in rule_result.signal_overrides
        )
        # Aktionen aus Regel-To-dos (require_document/suggest_prozess).
        actions = tuple(
            ItemAction(kind=k, target=t)
            for (k, t) in rule_result.todo_actions.get(item_code, [])
        )
        out.append(DerivedItem(
            item_code=item_code, qb_key=qb_key, readiness=readiness,
            text=text, actions=actions, unanswered=unanswered,
        ))
    return out


def _derive_from_catalog(
    catalog_tree: list,
    facts: Any,
    intake_by_item: dict[int, list[IntakeQuestionAnswer]] | None = None,
    legacy_by_item: dict[int, str | None] | None = None,
    *,
    pruefteil: str,
) -> ReadinessResult:
    """Katalog-Form von derive() (P2 §6.7). Reine Funktion, schreibt NICHTS."""
    catalog = Catalog.from_tree(catalog_tree, pruefteil)
    rule_result = rules_engine.evaluate(facts, catalog, pruefteil=pruefteil)
    derived_items = _build_derived_items(catalog_tree, rule_result, intake_by_item, legacy_by_item)
    result = _derive_items(derived_items)

    # Reichere Bereitschafts-/Strang-Struktur (additiv, §5.1).
    result.readiness = _build_readiness_struct(derived_items, rule_result, pruefteil)
    result.rule_result = rule_result
    return result


def _build_readiness_struct(
    items: list[DerivedItem], rule_result: RuleResult, pruefteil: str
) -> dict:
    """Baut das additive ``readiness``-Feld (§5.1): QB-Kacheln + Stränge + gesamt."""
    by_qb: dict[str, list[DerivedItem]] = {}
    for it in items:
        by_qb.setdefault(it.qb_key, []).append(it)

    qb_struct: dict[str, dict] = {}
    for qb, qb_items in by_qb.items():
        verteilung = {STARK: 0, TEIL: 0, OFFEN: 0, NZ: 0}
        belegte = 0
        relevante = 0
        for it in qb_items:
            r = it.readiness
            verteilung[r.signal] = verteilung.get(r.signal, 0) + 1
            if r.scorable:
                relevante += 1
            if it.item_code in rule_result.belegt_items:
                belegte += 1
        qb_struct[qb] = {
            "bereitschaft": qb_ampel([it.readiness for it in qb_items]),
            "verteilung": verteilung,
            "relevante_items": relevante,
            "belegte_items": belegte,
            "reason": rule_result.reason_for(qb),
        }

    # gesamt-Bereitschaftsgrad = Anteil (stark) an relevanten bewertbaren Items.
    scorable_items = [it for it in items if it.readiness.scorable]
    stark_count = sum(1 for it in scorable_items if it.readiness.signal == STARK)
    grad = round(stark_count / len(scorable_items), 4) if scorable_items else 0.0
    overall = _overall_ampel({qb: v["bereitschaft"] for qb, v in qb_struct.items()})

    # Stränge (Befund 4): je Strang die schlechteste QB-Ampel.
    strang_map = _strang_map(pruefteil)
    strang_ampeln: dict[str, list[str]] = {}
    for qb, v in qb_struct.items():
        strang = strang_map.get(qb, "ergebnis")
        strang_ampeln.setdefault(strang, []).append(v["bereitschaft"])
    straenge = {
        s: _overall_ampel({i: a for i, a in enumerate(ampeln)})
        for s, ampeln in strang_ampeln.items()
    }

    return {
        "qb": qb_struct,
        "gesamt": {"bereitschaftsgrad": grad, "ampel": overall},
        "straenge": straenge,
        "framing": "bereitschaft",
    }


def build_action_plan(
    catalog_tree: list,
    facts: Any,
    intake_by_item: dict[int, list[IntakeQuestionAnswer]] | None = None,
    legacy_by_item: dict[int, str | None] | None = None,
    rule_result: RuleResult | None = None,
    *,
    pruefteil: str,
) -> ActionPlan:
    """Nachfolger von build_gaps (P2 §6.7): Stärken + To-dos je QB, priorisiert.

    QB4/freitext (scorable=False) erzeugt NIE ein To-do (Querschnitt-Befund 3).
    severe (D) → Prio 0, offen → 1, teil-unbelegt → 2. ``belegt`` entfernt das
    Dokument-To-do (das Item wird zur Stärke). Reine Funktion.
    """
    catalog = Catalog.from_tree(catalog_tree, pruefteil)
    if rule_result is None:
        rule_result = rules_engine.evaluate(facts, catalog, pruefteil=pruefteil)
    derived_items = _build_derived_items(catalog_tree, rule_result, intake_by_item, legacy_by_item)

    staerken: list[PlanStaerke] = []
    todos_by_qb: dict[str, list[PlanTodo]] = {}

    for it in derived_items:
        r = it.readiness
        if not r.scorable:
            continue  # QB4 nie Lücke, nie Stärke-Pflicht
        belegt = it.item_code in rule_result.belegt_items
        if r.signal == STARK:
            staerken.append(PlanStaerke(
                item_code=it.item_code, qb_key=it.qb_key, titel=it.text,
                beleg_kind="dokument" if belegt else None,
            ))
            continue
        # offen/teil ODER bewertbar-unbeantwortet (build_gaps-Parität) → To-do.
        is_todo = r.signal in (OFFEN, TEIL) or it.unanswered
        if not is_todo:
            continue  # nz (angeboten, aber nicht zutreffend) → kein To-do
        # erste Aktion als Ein-Klick-Vorschlag (Vorlage hat Vorrang).
        aktion = None
        if it.actions:
            a0 = it.actions[0]
            aktion = (a0.kind, a0.target)
        else:
            tpls = _template_fallback(it.item_code, pruefteil)
            if tpls:
                aktion = ("dokument", tpls[0])
        if r.severe:
            prioritaet = 0
        elif r.signal == TEIL:
            prioritaet = 2
        else:  # offen oder unbeantwortet
            prioritaet = 1
        warum = rule_result.reason_for(it.item_code) or _default_warum_for(r, it.unanswered)
        todos_by_qb.setdefault(it.qb_key, []).append(PlanTodo(
            item_code=it.item_code, qb_key=it.qb_key, titel=it.text,
            warum=warum, aktion=aktion, prioritaet=prioritaet, severe=r.severe,
        ))

    for qb in todos_by_qb:
        todos_by_qb[qb].sort(key=lambda t: (t.prioritaet, t.item_code))

    total = sum(len(v) for v in todos_by_qb.values())
    staerken.sort(key=lambda s: (s.qb_key, s.item_code))
    return ActionPlan(staerken=staerken, todos_by_qb=todos_by_qb, total_todos=total)


def _default_warum_for(r: ItemReadiness, unanswered: bool) -> str:
    if unanswered:
        return "Noch nicht bewertet — Nachweis/Vorlage einrichten und freigeben."
    return _default_warum(r)


def _default_warum(r: ItemReadiness) -> str:
    if r.severe:
        return "Eingetretene Gefährdung — sofortiger Handlungsbedarf (MD-K.O.-Kriterium)."
    if r.signal == OFFEN:
        return "Noch nicht belegt — Nachweis/Vorlage einrichten."
    return "Teilweise vorhanden — vervollständigen und freigeben."


def _template_fallback(item_code: str, pruefteil: str) -> list[str] | None:
    from app.services.item_template_map import template_ids_for_item
    return template_ids_for_item(item_code, pruefteil)
