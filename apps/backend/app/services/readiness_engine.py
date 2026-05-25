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


@dataclass(frozen=True)
class ReadinessResult:
    qb_ampeln: dict[str, str]
    overall_ampel: str
    overall_ampel_reason: str      # Erklärung: warum overall_ampel = schlechtester QB (#71)
    massnahmen: list[Massnahme]    # geordnet: severe → offen → teil
    staerken: list[StaerkeItem]    # Items mit Signal „stark" (item_code + text + qb_key) (#37)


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


def derive(items: list[DerivedItem]) -> ReadinessResult:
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
