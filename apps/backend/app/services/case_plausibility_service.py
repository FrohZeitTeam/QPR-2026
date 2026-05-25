"""case_plausibility_service — Fall-/Plausibilitäts-Kernlogik (Projekt P3, R2).

Zweiteilig, exakt nach dem Muster readiness_engine/readiness_service:

1. **Reine, unit-testbare Funktionen** (kein DB/IO) für die Plausibilitäts-Checks
   und die Strang-/Ampel-Ableitung. Hier sitzen die [FACHABNAHME]-Stellen und die
   Falsch-grün-Invarianten (§6.3).
2. **DB-lesende Assembler** (build_case_plausibility, get_fall_plausibilitaet),
   die die Kette aus der DB laden und die reinen Checks anwenden.

⚠️ HAFTUNGSNAHES MODUL. Leitprinzip durchgängig: **lieber falsch-gelb als
falsch-grün**. Solange keine dokumentierte Fachabnahme vorliegt, gibt das Modul
KEINE „grünen" Ergebnis-Signale aus (siehe FACHABNAHME_AKTIV).

Liest Fakten/Signale über die P2-Engine (aggregate_signals) — dupliziert keine
Signal-Logik. Liest Primärdaten (events) read-only; dupliziert keine Primärdaten.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

# P2-Signal-Skala + Aggregation wiederverwenden (keine eigene Signal-Logik).
from app.services.readiness_engine import (
    NZ,
    OFFEN,
    STARK,
    TEIL,
    aggregate_signals,
    signal_to_ampel,
)

# ── Kanonische Enums (§6.1) — load-bearing, früh + stabil fixiert ───────────────
GLIED_INTERN = ("bedarf", "planung", "durchfuehrung", "wirksamkeit", "nachsteuerung")
SIGNALS = (STARK, TEIL, OFFEN, NZ)
SIGNAL_STRAENGE = ("ergebnisqualitaet", "schutz", "info")
SCHWEREN = ("hinweis", "risiko", "schwer")

# Plausibilitäts-Befund-Slugs (= regel_code; stabil, P8 mappt darauf).
BEDARF_OHNE_PLAN = "bedarf_ohne_plan"
PLAN_OHNE_DURCHFUEHRUNG = "plan_ohne_durchfuehrung"
MASSNAHME_OHNE_WIRKUNG = "massnahme_ohne_wirkung"
EREIGNIS_OHNE_REAKTION = "ereignis_ohne_reaktion"
NEGATIVE_FOLGE_EINGETRETEN = "negative_folge_eingetreten"
KETTE_NUR_DOKU = "kette_nur_doku"

PLAUSIBILITAETS_BEFUND = (
    BEDARF_OHNE_PLAN,
    PLAN_OHNE_DURCHFUEHRUNG,
    MASSNAHME_OHNE_WIRKUNG,
    EREIGNIS_OHNE_REAKTION,
    NEGATIVE_FOLGE_EINGETRETEN,
    KETTE_NUR_DOKU,
)

# [FACHABNAHME] Glied-Mapping intern (5) ↔ extern für P8 (4), §6.1.
# Zusammenfassung darf keine D-Schwere verschlucken: ereignis_ohne_reaktion /
# negative_folge_eingetreten bleiben als eigener Befund sichtbar (siehe Checks).
_GLIED_EXTERN: dict[str, str] = {
    "bedarf": "bedarf",
    "planung": "planung",
    "durchfuehrung": "massnahme",
    "wirksamkeit": "ergebnis",
    "nachsteuerung": "ergebnis",
}


def glied_extern(glied_intern: str) -> str:
    """Projiziert ein internes 5er-Glied auf das externe 4er-Enum (P8)."""
    return _GLIED_EXTERN.get(glied_intern, glied_intern)


# [FACHABNAHME] Scharfschalt-Gate (Akzeptanzkriterium 9, §6, §12).
# Solange False, gibt das Modul KEINE „gruen"-Ergebnis-Ampel aus — die beste
# Ergebnis-Ampel ist dann „gelb" (lieber falsch-gelb als falsch-grün). Erst nach
# dokumentierter QPR-Fachabnahme (Datum/Person/Version) auf True schalten.
FACHABNAHME_AKTIV = False


# ── Schwere-Rang (für Deckelung) ───────────────────────────────────────────────
# [FACHABNAHME] Schwere-Skala mappt grob auf B/C/D-Denken; "schwer" = D-Verdacht.
_SCHWERE_RANK = {"hinweis": 1, "risiko": 2, "schwer": 3}

# Strang-Zuordnung je QB-Aspekt-QB (analog readiness_engine._STRANG_*), aber auf
# die P3-Strang-Namen abgebildet: ergebnisqualitaet / schutz / info.
# [FACHABNAHME] 1a: QB1-3 Ergebnisqualität, QB4 Schutz (beschreibend, nie benotet),
#               QB5 QM/Hygiene -> auf Fall-Ebene NICHT gezeigt (Kategorienfehler).
#               1b: QB1 Ergebnisqualität, QB2 Schutz, QB3 QM (nicht gezeigt).
_STRANG_1A = {"QB1": "ergebnisqualitaet", "QB2": "ergebnisqualitaet",
              "QB3": "ergebnisqualitaet", "QB4": "schutz"}
_STRANG_1B = {"QB1": "ergebnisqualitaet", "QB2": "schutz"}


def strang_for_qb(qb_key: str, pruefteil: str) -> str | None:
    """Strang eines QB je Prüfteil; None = gehört nicht auf die Fall-Ebene (QB5/QB3-1b)."""
    table = _STRANG_1B if pruefteil == "1b" else _STRANG_1A
    return table.get(qb_key)


# ══════════════════════════════════════════════════════════════════════════════
# Reine Datenstrukturen
# ══════════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Glied:
    """Ein Kettenglied (rein, ohne DB)."""

    glied_intern: str
    signal: str
    signal_strang: str = "ergebnisqualitaet"
    item_code: str | None = None
    has_event: bool = False          # verknüpftes Ereignis (belegt_durch_event_id)
    event_reaktion_belegt: bool = False  # EventAction.result_text vorhanden
    negative_folgen: bool = False    # eingetretene negative Folge (C↔D-Logik)
    nur_doku: bool = False           # wirksamkeit nur „dokumentiert", kein Real-Indikator


@dataclass(frozen=True)
class AspectChain:
    """Die Kette eines Fall × QB-Aspekts."""

    qb_key: str
    aspect_code: str
    glieder: list[Glied]

    def glied(self, name: str) -> Glied | None:
        for g in self.glieder:
            if g.glied_intern == name:
                return g
        return None


@dataclass(frozen=True)
class Finding:
    """Ein abgeleiteter Plausibilitäts-Befund (rein)."""

    regel_code: str
    qb_key: str
    aspect_code: str
    item_code: str | None
    schwere: str
    signal_strang: str
    begruendung: str
    glied_intern: str | None = None
    kettenglied: str | None = None  # extern (P8)


# ══════════════════════════════════════════════════════════════════════════════
# §6.2 — Plausibilitäts-Checks (reine Funktionen)
# ══════════════════════════════════════════════════════════════════════════════
#
# Jeder Check: predicate über eine AspectChain -> Finding | None.
# [FACHABNAHME] für JEDE Schwere-Zuordnung unten (haftungsrelevant).


def _belegt(signal: str | None) -> bool:
    """Ein Glied gilt als „belegt"/bearbeitet, wenn sein Signal stark oder teil ist.

    offen = Lücke; nz = nicht zutreffend (kein Defizit). Ein fehlendes Glied
    (None) zählt als offen (unbeantwortet ≠ grün, Invariante 1).
    """
    return signal in (STARK, TEIL)


def _sig(g: Glied | None) -> str:
    """Signal eines (ggf. fehlenden) Glieds — fehlend → offen (Lücke)."""
    return g.signal if g is not None else OFFEN


def check_bedarf_ohne_plan(chain: AspectChain) -> Finding | None:
    """Bedarf erfasst (stark/teil), aber Planung offen → Bruch.

    [FACHABNAHME] Schwere=risiko (C-Denken): erkannter Bedarf ohne Maßnahme im
    Plan ist ein Befund, den ein MD im Gespräch sofort aufgreift.
    """
    bedarf = chain.glied("bedarf")
    planung = chain.glied("planung")
    if bedarf is not None and _belegt(bedarf.signal) and _sig(planung) == OFFEN:
        return _make_finding(
            chain, BEDARF_OHNE_PLAN, "risiko", "planung", planung,
            "Bedarf ist erfasst, aber im Plan ist keine passende Maßnahme hinterlegt.",
        )
    return None


def check_plan_ohne_durchfuehrung(chain: AspectChain) -> Finding | None:
    """Planung vorhanden, aber Durchführung offen.

    [FACHABNAHME] Schwere=risiko: geplante, aber nicht erbrachte Maßnahme.
    """
    planung = chain.glied("planung")
    durchf = chain.glied("durchfuehrung")
    if planung is not None and _belegt(planung.signal) and _sig(durchf) == OFFEN:
        return _make_finding(
            chain, PLAN_OHNE_DURCHFUEHRUNG, "risiko", "durchfuehrung", durchf,
            "Eine Maßnahme ist geplant, aber es ist keine Durchführung belegt.",
        )
    return None


def check_massnahme_ohne_wirkung(chain: AspectChain) -> Finding | None:
    """Maßnahme durchgeführt, aber Wirksamkeit offen.

    [FACHABNAHME] Schwere=risiko: Kernfrage des MD (qb2.md QB2.1.2 Folgefrage) —
    Doku der Durchführung allein belegt keine Wirkung. Invariante 2.
    """
    durchf = chain.glied("durchfuehrung")
    wirk = chain.glied("wirksamkeit")
    if durchf is not None and _belegt(durchf.signal) and _sig(wirk) == OFFEN:
        return _make_finding(
            chain, MASSNAHME_OHNE_WIRKUNG, "risiko", "wirksamkeit", wirk,
            "Eine Maßnahme ist durchgeführt, aber ihre Wirkung ist nicht überprüft "
            "(keine eigenständige Wirksamkeits-Bewertung).",
        )
    return None


def check_ereignis_ohne_reaktion(chain: AspectChain) -> Finding | None:
    """Ereignis eingetreten, aber keine Nachsteuerung/keine belegte Reaktion.

    [FACHABNAHME] Schwere=schwer (D-Verdacht): ein eingetretenes Ereignis (Sturz
    etc.) ohne dokumentierte Reaktion ist ein K.O.-naher Befund. Wird IMMER als
    eigener Befund ausgewiesen (die Maßnahme↔Ergebnis-Projektion §6.1 verschluckt
    ihn nicht).
    """
    for g in chain.glieder:
        if not g.has_event:
            continue
        nachst = chain.glied("nachsteuerung")
        reaktion_offen = _sig(nachst) == OFFEN
        # Reaktion gilt nur als belegt, wenn Nachsteuerung gesetzt UND (sofern am
        # Ereignis verknüpft) eine EventAction.result_text existiert.
        if reaktion_offen or not g.event_reaktion_belegt:
            return _make_finding(
                chain, EREIGNIS_OHNE_REAKTION, "schwer", "nachsteuerung", nachst,
                "Zu einem eingetretenen Ereignis ist keine dokumentierte Reaktion/"
                "Nachsteuerung belegt (mögliches D-Kriterium).",
                glied_for_extern="nachsteuerung",
            )
    return None


def check_negative_folge_eingetreten(chain: AspectChain) -> Finding | None:
    """Glied mit eingetretener negativer Folge.

    [FACHABNAHME] Schwere=schwer (D): negative_folgen=True ist die C↔D-Grenze
    (vgl. readiness.negative_folgen) — eine bereits eingetretene Schädigung.
    """
    for g in chain.glieder:
        if g.negative_folgen:
            return _make_finding(
                chain, NEGATIVE_FOLGE_EINGETRETEN, "schwer", g.glied_intern, g,
                "Es ist bereits eine negative Folge für die versorgte Person "
                "eingetreten (D-Kriterium, nicht nur Risiko).",
                glied_for_extern=g.glied_intern,
            )
    return None


def check_kette_nur_doku(chain: AspectChain) -> Finding | None:
    """Alle Glieder stark, aber Wirksamkeit nur „dokumentiert" (kein Real-Indikator).

    [FACHABNAHME] Schwere=hinweis, Strang=info: weicher Hinweis (Inaugenscheinnahme
    könnte widersprechen). Färbt die Ergebnis-Ampel NICHT (Strang-Isolation).
    """
    scorable = [g for g in chain.glieder if g.signal in (STARK, TEIL, OFFEN)]
    if not scorable:
        return None
    if all(g.signal == STARK for g in scorable):
        wirk = chain.glied("wirksamkeit")
        if wirk is not None and wirk.nur_doku:
            return Finding(
                regel_code=KETTE_NUR_DOKU,
                qb_key=chain.qb_key,
                aspect_code=chain.aspect_code,
                item_code=wirk.item_code,
                schwere="hinweis",
                signal_strang="info",
                begruendung=(
                    "Die Kette ist vollständig dokumentiert, aber die Wirksamkeit "
                    "stützt sich nur auf Doku — ein Realitäts-/Inaugenscheinnahme-"
                    "Indikator fehlt."
                ),
                glied_intern="wirksamkeit",
                kettenglied=glied_extern("wirksamkeit"),
            )
    return None


_CHECKS = (
    check_bedarf_ohne_plan,
    check_plan_ohne_durchfuehrung,
    check_massnahme_ohne_wirkung,
    check_ereignis_ohne_reaktion,
    check_negative_folge_eingetreten,
    check_kette_nur_doku,
)


def _make_finding(
    chain: AspectChain,
    regel_code: str,
    schwere: str,
    glied_name: str,
    glied: Glied | None,
    begruendung: str,
    *,
    glied_for_extern: str | None = None,
) -> Finding:
    extern_src = glied_for_extern or glied_name
    return Finding(
        regel_code=regel_code,
        qb_key=chain.qb_key,
        aspect_code=chain.aspect_code,
        item_code=glied.item_code if glied is not None else None,
        schwere=schwere,
        signal_strang=glied.signal_strang if glied is not None else "ergebnisqualitaet",
        begruendung=begruendung,
        glied_intern=glied_name,
        kettenglied=glied_extern(extern_src),
    )


def run_checks(chain: AspectChain) -> list[Finding]:
    """Wendet alle Checks (§6.2) auf eine Aspekt-Kette an. Reine Funktion."""
    out: list[Finding] = []
    for check in _CHECKS:
        f = check(chain)
        if f is not None:
            out.append(f)
    return out


# ══════════════════════════════════════════════════════════════════════════════
# §6.3 — Strang-getrennte Fall-Ampel (zentrale Falsch-grün-Mechanik)
# ══════════════════════════════════════════════════════════════════════════════


@dataclass
class StrangResult:
    ampel: str
    schwaechste_glieder: list[dict] = field(default_factory=list)


def _ergebnis_ampel(
    ergebnis_signals: list[str], findings: list[Finding]
) -> str:
    """[FACHABNAHME] Ergebnis-Ampel eines Falls aus den Ergebnisqualität-Gliedern.

    Verbindliche Falsch-grün-Invarianten (§6.3):
      (1) Unbeantwortet ≠ grün — ein offen-Signal deckelt auf rot (Lücke).
      (3) Severe deckelt — ein schwer/D-Befund setzt hart auf rot, unübertönbar.
      (Strang-Isolation (4) wird in compute_straenge erzwungen, weil hier NUR
       Ergebnisqualität-Signale + -Befunde hereingegeben werden.)
      Solange FACHABNAHME_AKTIV False: keine „gruen"-Ausgabe (max. „gelb").
    """
    # (3) Severe-Deckelung: ein schwerer Ergebnisqualität-Befund → hart rot.
    if any(f.schwere == "schwer" and f.signal_strang == "ergebnisqualitaet"
           for f in findings):
        return "rot"

    aggregated = aggregate_signals(ergebnis_signals)
    if aggregated == NZ:
        return "grau"  # nichts Bewertbares → neutral, nie grün
    ampel = signal_to_ampel(aggregated)  # offen→rot, teil→gelb, stark→gruen

    # Ein nicht-schwerer Plausibilitäts-Befund (risiko) darf nie „grün" stehen
    # lassen (lieber falsch-gelb): mindestens gelb.
    if ampel == "gruen" and any(
        f.signal_strang == "ergebnisqualitaet" for f in findings
    ):
        ampel = "gelb"

    # Scharfschalt-Gate: keine grünen Signale vor dokumentierter Fachabnahme.
    if ampel == "gruen" and not FACHABNAHME_AKTIV:
        ampel = "gelb"
    return ampel


def _beschreibend_ampel(signals: list[str]) -> str:
    """Schutz/Info-Strang: beschreibend, NIE benotet → liefert „grau" als Ampel.

    [FACHABNAHME] qb4.md §0: Schutz ist beschreibend; ein offener Schutz-Punkt
    darf die Ergebnis-Ampel nicht färben. Wir zeigen den Strang separat als
    Bearbeitungsstand (grau = neutral), nicht als Note.
    """
    return "grau"


def compute_straenge(
    chains: list[AspectChain], findings: list[Finding], pruefteil: str
) -> dict[str, StrangResult]:
    """Strang-getrennte Fall-Ampeln (§6.3). Reine Funktion.

    Strang-Isolation (Invariante 4): Schutz-/Info-Glieder fließen NICHT in die
    Ergebnis-Ampel und umgekehrt. QB5 (1a) / QB3 (1b) werden gar nicht
    einbezogen (gehören nicht auf die Fall-Ebene).
    """
    erg_signals: list[str] = []
    schutz_signals: list[str] = []
    erg_schwach: list[dict] = []
    schutz_schwach: list[dict] = []

    for chain in chains:
        strang = strang_for_qb(chain.qb_key, pruefteil)
        if strang is None:
            continue  # QB5/QB3-1b: nicht auf Fall-Ebene
        for g in chain.glieder:
            # Glied-Strang gewinnt, falls explizit gesetzt (z. B. info via kette_nur_doku);
            # sonst QB-Strang. Aber Ergebnis-Ampel zieht NUR ergebnisqualitaet.
            g_strang = g.signal_strang or strang
            if g_strang == "ergebnisqualitaet":
                if g.signal in (STARK, TEIL, OFFEN):
                    erg_signals.append(g.signal)
                if g.signal == OFFEN:
                    erg_schwach.append(_schwach_entry(chain, g))
            elif g_strang == "schutz":
                schutz_signals.append(g.signal)
                if g.signal == OFFEN:
                    schutz_schwach.append(_schwach_entry(chain, g))

    erg_findings = [f for f in findings if f.signal_strang == "ergebnisqualitaet"]
    info_findings = [f for f in findings if f.signal_strang == "info"]

    return {
        "ergebnisqualitaet": StrangResult(
            ampel=_ergebnis_ampel(erg_signals, erg_findings),
            schwaechste_glieder=erg_schwach,
        ),
        "schutz": StrangResult(
            ampel=_beschreibend_ampel(schutz_signals),
            schwaechste_glieder=schutz_schwach,
        ),
        "info": StrangResult(
            ampel="grau",
            schwaechste_glieder=[
                {
                    "qb_key": f.qb_key,
                    "aspect_code": f.aspect_code,
                    "glied_intern": f.glied_intern,
                    "begruendung": f.begruendung,
                }
                for f in info_findings
            ],
        ),
    }


def _schwach_entry(chain: AspectChain, g: Glied) -> dict:
    return {
        "qb_key": chain.qb_key,
        "aspect_code": chain.aspect_code,
        "glied_intern": g.glied_intern,
        "kettenglied": glied_extern(g.glied_intern),
        "signal": g.signal,
        "item_code": g.item_code,
    }


# ══════════════════════════════════════════════════════════════════════════════
# DB-lesende Assembler
# ══════════════════════════════════════════════════════════════════════════════


def _load_case(db: Session, org_id: int, case_token: str):
    """Lädt einen Fall org-scoped (Cross-Tenant → None, Aufrufer macht 404)."""
    from app.models.case_plausibility import CareCase

    return (
        db.query(CareCase)
        .filter(CareCase.public_token == case_token, CareCase.org_id == org_id)
        .one_or_none()
    )


def _chains_for_case(db: Session, org_id: int, case_id: int) -> list[AspectChain]:
    """Baut die AspectChains eines Falls aus case_chain_links + Event-Belegen."""
    from app.models.case_plausibility import CaseChainLink
    from app.models.event import Event, EventAction

    links = (
        db.query(CaseChainLink)
        .filter(CaseChainLink.org_id == org_id, CaseChainLink.case_id == case_id)
        .order_by(CaseChainLink.qb_key, CaseChainLink.aspect_code, CaseChainLink.id)
        .all()
    )

    # Event-Belege vorab laden (Bedarf-/Nachsteuerung-Nachweise).
    event_ids = {ln.belegt_durch_event_id for ln in links if ln.belegt_durch_event_id}
    events: dict[int, Event] = {}
    reaktion_belegt: dict[int, bool] = {}
    if event_ids:
        for ev in (
            db.query(Event)
            .filter(Event.org_id == org_id, Event.id.in_(event_ids))
            .all()
        ):
            events[ev.id] = ev
        # EventAction.result_text = dokumentierte Reaktion/Nachsteuerung.
        for action in (
            db.query(EventAction)
            .filter(
                EventAction.org_id == org_id,
                EventAction.event_id.in_(event_ids),
            )
            .all()
        ):
            if action.result_text:
                reaktion_belegt[action.event_id] = True

    by_aspect: dict[tuple[str, str], list[Glied]] = {}
    for ln in links:
        has_event = bool(ln.belegt_durch_event_id and ln.belegt_durch_event_id in events)
        glied = Glied(
            glied_intern=ln.glied,
            signal=ln.signal,
            signal_strang=ln.signal_strang,
            item_code=ln.item_code,
            has_event=has_event,
            event_reaktion_belegt=(
                reaktion_belegt.get(ln.belegt_durch_event_id, False)
                if ln.belegt_durch_event_id
                else False
            ),
            # negative_folgen / nur_doku werden über die Notiz-Konvention nicht
            # gespeichert; sie kommen aus dem verknüpften Event (severity kritisch)
            # bzw. bleiben False, bis ein explizites Feld existiert. Konservativ:
            # ein kritisches Ereignis am Glied signalisiert eine eingetretene Folge.
            negative_folgen=bool(
                has_event and events[ln.belegt_durch_event_id].severity == "kritisch"
            ),
            nur_doku=False,
        )
        by_aspect.setdefault((ln.qb_key, ln.aspect_code), []).append(glied)

    return [
        AspectChain(qb_key=qb, aspect_code=ac, glieder=glieder)
        for (qb, ac), glieder in by_aspect.items()
    ]


def recompute_findings(db: Session, org_id: int, case_id: int) -> list:
    """Materialisiert die Plausibilitäts-Befunde eines Falls neu (Cache, §4.3).

    Wird bei jeder Kettenänderung getriggert. Reine Checks → DB-Cache. Erst alle
    alten Befunde des Falls löschen, dann neu schreiben (idempotent pro Aufruf).
    """
    from app.models.case_plausibility import CasePlausibilityFinding

    case = (
        db.query(_CareCaseModel())
        .filter_by(id=case_id, org_id=org_id)
        .one_or_none()
    )
    if case is None:
        return []

    chains = _chains_for_case(db, org_id, case_id)
    findings: list[Finding] = []
    for chain in chains:
        findings.extend(run_checks(chain))

    # alte Befunde wegräumen
    db.query(CasePlausibilityFinding).filter(
        CasePlausibilityFinding.org_id == org_id,
        CasePlausibilityFinding.case_id == case_id,
    ).delete(synchronize_session=False)

    written = []
    for f in findings:
        row = CasePlausibilityFinding(
            org_id=org_id,
            case_id=case_id,
            regel_code=f.regel_code,
            qb_key=f.qb_key,
            aspect_code=f.aspect_code,
            item_code=f.item_code,
            schwere=f.schwere,
            signal_strang=f.signal_strang,
            begruendung=f.begruendung,
            vertretbar=None,
        )
        db.add(row)
        written.append(row)
    db.commit()
    return written


def _CareCaseModel():
    from app.models.case_plausibility import CareCase

    return CareCase


def build_case_plausibility(db: Session, org_id: int, case_token: str) -> dict | None:
    """(§6.4a) Volles Fall-Detail (UI/Mappe). Rein lesend.

    Liefert None, wenn der Fall nicht zur Org gehört (Aufrufer → 404).
    Nutzt die persistierten Befunde (vertretbar-Quittungen bleiben erhalten),
    fällt aber auf eine Live-Berechnung zurück, falls keine vorliegen.
    """
    from app.models.case_plausibility import CasePlausibilityFinding

    case = _load_case(db, org_id, case_token)
    if case is None:
        return None

    chains = _chains_for_case(db, org_id, case.id)

    # Befunde aus dem Cache (mit vertretbar-Quittung).
    cached = (
        db.query(CasePlausibilityFinding)
        .filter(
            CasePlausibilityFinding.org_id == org_id,
            CasePlausibilityFinding.case_id == case.id,
        )
        .order_by(CasePlausibilityFinding.id)
        .all()
    )
    # Für die Strang-Ampel die reinen Findings rekonstruieren (Schwere/Strang reichen).
    pure_findings = [
        Finding(
            regel_code=c.regel_code,
            qb_key=c.qb_key,
            aspect_code=c.aspect_code,
            item_code=c.item_code,
            schwere=c.schwere,
            signal_strang=c.signal_strang,
            begruendung=c.begruendung,
        )
        for c in cached
    ]
    if not cached:
        pure_findings = []
        for chain in chains:
            pure_findings.extend(run_checks(chain))

    straenge = compute_straenge(chains, pure_findings, case.pruefteil)

    return {
        "case": {
            "public_token": case.public_token,
            "person_ref": case.person_ref,
            "mobilitaet": case.mobilitaet,
            "kognition": case.kognition,
            "hkp_aufwand": case.hkp_aufwand,
            "pruefteil": case.pruefteil,
            "in_musterstichprobe": case.in_musterstichprobe,
            "status": case.status,
        },
        "chains": [
            {
                "qb_key": ch.qb_key,
                "aspect_code": ch.aspect_code,
                "glieder": [
                    {
                        "glied_intern": g.glied_intern,
                        "kettenglied": glied_extern(g.glied_intern),
                        "signal": g.signal,
                        "signal_strang": g.signal_strang,
                        "item_code": g.item_code,
                    }
                    for g in ch.glieder
                ],
            }
            for ch in chains
        ],
        "findings": [
            {
                "id": c.id,
                "regel_code": c.regel_code,
                "qb_key": c.qb_key,
                "aspect_code": c.aspect_code,
                "item_code": c.item_code,
                "schwere": c.schwere,
                "signal_strang": c.signal_strang,
                "begruendung": c.begruendung,
                "vertretbar": c.vertretbar,
            }
            for c in cached
        ]
        if cached
        else [
            {
                "id": None,
                "regel_code": f.regel_code,
                "qb_key": f.qb_key,
                "aspect_code": f.aspect_code,
                "item_code": f.item_code,
                "schwere": f.schwere,
                "signal_strang": f.signal_strang,
                "begruendung": f.begruendung,
                "vertretbar": None,
            }
            for f in pure_findings
        ],
        "straenge": {
            name: {
                "ampel": sr.ampel,
                "schwaechste_glieder": sr.schwaechste_glieder,
            }
            for name, sr in straenge.items()
        },
        "disclaimer": (
            "Selbsteinschätzung, keine MD-Bewertung und keine Qualitätsnote."
        ),
        "fachabnahme_aktiv": FACHABNAHME_AKTIV,
    }


@dataclass(frozen=True)
class FallBefund:
    """(§6.4b) Flacher Befund für die P8-Schnittstelle. Nur Pseudonyme."""

    fall_id: str          # = care_cases.person_ref (Pseudonym)
    qb_key: str
    aspekt_code: str
    item_code: str | None
    kettenglied: str      # extern {bedarf, planung, massnahme, ergebnis}
    glied_intern: str | None
    signal: str
    plausibilitaets_befund: str
    begruendung: str
    bewertungstyp: str | None = None


def get_fall_plausibilitaet(
    db: Session, org_id: int, qb_key: str | None = None
) -> list[FallBefund]:
    """(§6.4b) P8-Schnittstelle: flache FallBefund-Liste über alle Fälle der Org.

    Rein lesend, org-scoped (Cross-Tenant → leere/fremde Daten unmöglich, da
    hart org-gefiltert), optional QB-gefiltert. Muster wie facts_service.build_facts.
    Jeder FallBefund trägt das Pseudonym (person_ref), NIE PII.
    """
    from app.models.case_plausibility import CareCase, CasePlausibilityFinding

    q = (
        db.query(CasePlausibilityFinding, CareCase)
        .join(CareCase, CareCase.id == CasePlausibilityFinding.case_id)
        .filter(
            CasePlausibilityFinding.org_id == org_id,
            CareCase.org_id == org_id,
            CareCase.status == "aktiv",
        )
    )
    if qb_key is not None:
        q = q.filter(CasePlausibilityFinding.qb_key == qb_key)
    q = q.order_by(CareCase.id, CasePlausibilityFinding.id)

    out: list[FallBefund] = []
    for finding, case in q.all():
        # glied_intern aus dem Cache nicht persistiert → über regel_code grob mappen.
        glied_intern = _glied_intern_for_regel(finding.regel_code)
        out.append(
            FallBefund(
                fall_id=case.person_ref,
                qb_key=finding.qb_key,
                aspekt_code=finding.aspect_code,
                item_code=finding.item_code,
                kettenglied=glied_extern(glied_intern) if glied_intern else "ergebnis",
                glied_intern=glied_intern,
                signal=OFFEN,  # Befunde entstehen an offenen/gebrochenen Gliedern
                plausibilitaets_befund=finding.regel_code,
                begruendung=finding.begruendung,
                bewertungstyp=None,
            )
        )
    return out


# Grobe Rückprojektion regel_code → betroffenes internes Glied (für P8-Enum).
_REGEL_TO_GLIED = {
    BEDARF_OHNE_PLAN: "planung",
    PLAN_OHNE_DURCHFUEHRUNG: "durchfuehrung",
    MASSNAHME_OHNE_WIRKUNG: "wirksamkeit",
    EREIGNIS_OHNE_REAKTION: "nachsteuerung",
    NEGATIVE_FOLGE_EINGETRETEN: "wirksamkeit",
    KETTE_NUR_DOKU: "wirksamkeit",
}


def _glied_intern_for_regel(regel_code: str) -> str | None:
    return _REGEL_TO_GLIED.get(regel_code)


# ══════════════════════════════════════════════════════════════════════════════
# §7 — Stichproben-Vorschlag (~9er-Mix nach Differenzierungsmerkmalen)
# ══════════════════════════════════════════════════════════════════════════════
#
# Reine Vorschlagslogik: aus den vorhandenen aktiven Fällen einen Mix wählen, der
# die MD-Stichproben-Achsen (Mobilität/Kognition/HKP-Aufwand) abdeckt. KEINE Note,
# nur Mix + die schwächsten Glieder über die Auswahl.


def suggest_stichprobe(cases: list[dict], ziel: int = 9) -> list[str]:
    """Wählt aus aktiven Fällen einen ~9er-Mix (Token-Liste).

    Greedy nach Diversität der Differenzierungsmerkmale: bevorzugt Fälle, die eine
    bislang unterrepräsentierte (mobilitaet, kognition, hkp_aufwand)-Kombination
    bringen. Reine Funktion über [{token, mobilitaet, kognition, hkp_aufwand}].
    """
    seen: set[tuple] = set()
    chosen: list[str] = []
    rest: list[dict] = []

    for c in cases:
        key = (c.get("mobilitaet"), c.get("kognition"), c.get("hkp_aufwand"))
        if key not in seen:
            seen.add(key)
            chosen.append(c["token"])
        else:
            rest.append(c)
        if len(chosen) >= ziel:
            return chosen[:ziel]

    # Auffüllen mit den restlichen Fällen bis zum Ziel.
    for c in rest:
        if len(chosen) >= ziel:
            break
        chosen.append(c["token"])
    return chosen[:ziel]
