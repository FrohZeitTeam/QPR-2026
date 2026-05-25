"""fachgespraech_service — Kernlogik des KI-Fachgespräch-Simulators (Projekt P8).

Ein dialogbasierter Simulator, der eine MD-Gesprächsprüfung nachstellt: die KI
stellt prüfungstypische Fachfragen je QB, bewertet die Antwort gegen den
fachlichen Soll-Maßstab (A/B/C/D bzw. ja/nein bzw. Freitext) und gibt begründetes
Feedback mit Quellen-Bezug (item_code).

VERBINDLICHE GATES (Spec §10/§12 — Patientensicherheit/DSGVO/AI):

  * RAG-Grounding NUR auf den QB-Katalog-Auszug (checklist_aspects/items als
    Soll-Maßstab) + facts_service.build_facts (einrichtungsspezifischer Kontext,
    PII-gefiltert). Jeder referenzierte item_code wird serverseitig gegen den
    geladenen Auszug validiert (``_validate_grounding``).
  * KEIN Schreibzugriff auf readiness_*/org_facts — dieses Modul schreibt
    ausschließlich in fachgespraech_sessions/_turns (reiner Übungs-Indikator).
  * DSGVO Art. 9: keine Klarnamen versorgter Personen — der facts-Kontextblock
    enthält nur unkritische, profilbezogene fact_keys (Allowlist).
  * Anti-Falsch-grün: leere/ausweichende Antworten werden NIE mit A/B/„ja"
    bewertet, sondern auf „offen"/C heruntergestuft (``_guard_against_false_green``).
  * Echtes 503 ohne API-Key (kein Stub-Gespräch) — via ki_service.is_configured.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect
from app.models.fachgespraech import FachgespraechSession, FachgespraechTurn
from app.repositories import checklist_repository
from app.services import facts_service, ki_service

# ── Konstanten ────────────────────────────────────────────────────────────────

MODES = ("einfach", "standard", "streng")
_MODE_LABEL = {
    "einfach": "einfach (wohlwollend, viele Hilfen)",
    "standard": "standard (realistische Prüfsituation)",
    "streng": "streng (sehr kritisch, wie eine harte MD-Prüfung)",
}

# Mindestzahl der Fragen je Session (Akzeptanzkriterium §9.2).
MIN_TURNS = 5
MAX_TURNS = 12

# Dauerhafter Übungs-Disclaimer (Spec §12) — in jeder API-Antwort + UI präsent.
DISCLAIMER = (
    "Übungs- und Vorbereitungshilfe — ersetzt keine echte Prüfung, keine "
    "Beratung und keine Rechtsberatung. Die Einschätzungen sind kein Nachweis "
    "der Prüfungsreife."
)

# A/B/C/D verbatim aus docs/qpr-fachgrundlagen.md §4 (für den System-Prompt).
_ABCD_DEFINITION = (
    "A = Keine Auffälligkeit (Anforderungen vollständig erfüllt). "
    "B = Auffälligkeit ohne erkennbares Risiko (Abweichung, aber keine negativen "
    "Folgen zu erwarten). "
    "C = Defizit mit Risiko negativer Folgen (Mängel dokumentiert, konkretes "
    "Gefährdungspotenzial). "
    "D = Defizit mit bereits eingetretenen negativen Folgen für die versorgte Person."
)

# PII-sichere Allowlist der fact_keys, die in den RAG-Kontextblock fließen dürfen.
# Bewusst eng: einrichtungsbezogenes Profil (Prüfteil, Leistungen, Personal-
# Aggregat) — KEINE Kontakt-PII, kein Klarname versorgter Personen (DSGVO §12).
_FACTS_CONTEXT_KEYS: tuple[str, ...] = (
    "org.pruefteil",
    "leistung.aki",
    "leistung.phkp",
    "staff.count",
    "staff.functions",
    "staff.qualifications",
    "org.pflegesoftware",
)

# Marker für leere/ausweichende Antworten (Anti-Falsch-grün, §10/§12). Konservativ.
_EVASIVE_PATTERNS = (
    "weiß ich nicht",
    "weiss ich nicht",
    "keine ahnung",
    "kein plan",
    "weiß nicht",
    "weiss nicht",
    "k.a.",
    "keine angabe",
    "?",
)
_MIN_ANSWER_CHARS = 12


# ── QB-Optionen je Prüfteil ───────────────────────────────────────────────────


def list_options(db: Session, pruefteil: str) -> dict:
    """Verfügbare QBs (gefiltert nach Prüfteil) + Modi.

    Liest die aktive Katalogversion des Prüfteils und liefert nur tatsächlich
    vorhandene QBs (z. B. kein QB4/QB5 für 1b) — Akzeptanzkriterium §9.1.
    """
    version = checklist_repository.get_active_version(db, pruefteil)
    qbs: list[dict] = []
    if version is not None:
        aspects = checklist_repository.get_tree(db, version.id)
        seen: dict[str, dict] = {}
        for a in aspects:
            if a.qb_key not in seen:
                seen[a.qb_key] = {
                    "qb_key": a.qb_key,
                    "qb_title": a.qb_title,
                    "bewertungstyp": a.bewertungstyp,
                }
        qbs = sorted(seen.values(), key=lambda q: q["qb_key"])
    return {
        "pruefteil": pruefteil,
        "qbs": qbs,
        "modes": [{"key": m, "label": _MODE_LABEL[m]} for m in MODES],
        "disclaimer": DISCLAIMER,
    }


# ── Katalog-Auszug (Soll-Maßstab, autoritativer Wissens-Anker) ────────────────


@dataclass
class CatalogExcerpt:
    """Der QB-Katalog-Auszug — Grounding-Anker. Die KI darf NUR hieraus ableiten."""

    qb_key: str
    qb_title: str
    bewertungstyp: str
    items: list[dict] = field(default_factory=list)  # {item_code, text, help, hint}

    @property
    def item_codes(self) -> set[str]:
        return {it["item_code"] for it in self.items}


def load_catalog_excerpt(db: Session, pruefteil: str, qb_key: str) -> CatalogExcerpt:
    """Lädt checklist_aspects/items des gewählten QB als Soll-Maßstab.

    Raises 404, wenn der QB im aktiven Katalog des Prüfteils nicht existiert
    (z. B. QB4 für 1b) — schützt auch gegen manipulierte Eingaben.
    """
    version = checklist_repository.get_active_version(db, pruefteil)
    if version is None:
        raise HTTPException(status_code=404, detail="Kein aktiver Katalog für diesen Prüfteil.")

    aspects: list[ChecklistAspect] = [
        a for a in checklist_repository.get_tree(db, version.id) if a.qb_key == qb_key
    ]
    if not aspects:
        raise HTTPException(
            status_code=404,
            detail=f"{qb_key} ist für Prüfteil {pruefteil} nicht verfügbar.",
        )

    items: list[dict] = []
    for a in aspects:
        for it in getattr(a, "_items", []) or []:
            items.append(
                {
                    "item_code": it.item_code,
                    "aspect_code": a.aspect_code,
                    "aspect_title": a.aspect_title,
                    "text": it.text,
                    "help_text": it.help_text or "",
                    "evidence_hint": it.evidence_hint or "",
                }
            )

    return CatalogExcerpt(
        qb_key=qb_key,
        qb_title=aspects[0].qb_title,
        bewertungstyp=aspects[0].bewertungstyp,
        items=items,
    )


# ── Facts-Kontextblock (einrichtungsspezifisch, PII-sicher) ───────────────────


def build_facts_context(db: Session, org_id: int) -> dict:
    """Kompakter, deterministischer RAG-Kontextblock aus build_facts.

    Read-only auf facts (P1). Nur Allowlist-Keys (kein Klarname, keine Kontakt-PII).
    Wird als facts_snapshot eingefroren (Reproduzierbarkeit + Grounding-Nachweis).
    """
    facts = facts_service.build_facts(db, org_id)
    out: dict[str, Any] = {}
    for key in _FACTS_CONTEXT_KEYS:
        if facts.has(key):
            out[key] = facts.get(key)
    return out


def _facts_context_text(facts_ctx: dict) -> str:
    """Rendert den Facts-Kontextblock als knappen, deterministischen Text."""
    if not facts_ctx:
        return "(kein einrichtungsspezifischer Kontext verfügbar)"
    lines = [f"- {k}: {v}" for k, v in sorted(facts_ctx.items())]
    return "\n".join(lines)


# ── Prompt-Bau (zweigeteilt für Caching) ──────────────────────────────────────


def _system_prompt(mode: str) -> str:
    """Stabiler System-Prompt (Rolle, A/B/C/D, strikte Regeln) — gecacht."""
    return (
        "Du bist ein:e erfahrene:r Prüfer:in des Medizinischen Dienstes (MD) und "
        "führst ein FACHGESPRÄCH zur Qualitätsprüfung (QPR ab 1.7.2026) mit einer "
        "Pflege-/Betreuungsfachkraft. Sprache: Deutsch, Anrede 'Sie'.\n\n"
        f"Schwierigkeitsgrad: {_MODE_LABEL.get(mode, mode)}.\n\n"
        "Bewertungsschema (verbatim, nicht abändern):\n"
        f"{_ABCD_DEFINITION}\n\n"
        "STRIKTE REGELN (nicht verhandelbar):\n"
        "1. Stelle und bewerte AUSSCHLIESSLICH auf Basis des mitgelieferten "
        "QB-Katalog-Auszugs (die Items mit item_code sind dein einziger "
        "Soll-Maßstab). Erfinde KEINE Paragraphen, Fristen, Normen oder "
        "Bewertungslogik aus Weltwissen.\n"
        "2. Jede Frage UND jede Bewertung MUSS sich auf genau ein item_code aus "
        "dem Auszug beziehen (Feld quelle_item_code). Nutze nur item_codes, die im "
        "Auszug vorkommen.\n"
        "3. Bei Unsicherheit oder ausweichender/leerer Antwort bewerte 'offen' "
        "(nie A/B/'ja' raten). Im Zweifel die strengere/offene Einstufung.\n"
        "4. Deklariere NIEMALS eine Prüfung als 'bestanden' und gib keine Garantie. "
        "Dies ist eine Übung, kein Urteil über die Prüfungsreife.\n"
        "5. Beziehe, wo sinnvoll, den einrichtungsspezifischen Kontext (facts) in "
        "die Frage ein, statt generisch zu fragen.\n"
        "6. Verlange KEINE Klarnamen versorgter Personen; weise bei Bedarf auf "
        "Pseudonyme hin."
    )


def _bewertungstyp_hint(bewertungstyp: str) -> str:
    if bewertungstyp == "binaer":
        return (
            "Dieser QB wird BINÄR bewertet: setze bewertung auf 'binaer_ja' "
            "(nachgewiesen) oder 'binaer_nein' (nicht nachgewiesen) oder 'offen'."
        )
    if bewertungstyp == "freitext":
        return (
            "Dieser QB ist ein FREITEXT-Bereich ohne Score: setze bewertung auf "
            "'freitext' und gib qualitatives Feedback (kein A/B/C/D erzwingen)."
        )
    return (
        "Dieser QB wird mit A/B/C/D bewertet. C/D nur mit konkret benanntem, "
        "katalog-belegtem Defizit — sonst 'offen'."
    )


def _catalog_text(excerpt: CatalogExcerpt) -> str:
    """Rendert den Katalog-Auszug als Prompt-Text (der gecachte Wissens-Anker)."""
    lines = [
        f"QB-KATALOG-AUSZUG — {excerpt.qb_key}: {excerpt.qb_title} "
        f"(Bewertungstyp: {excerpt.bewertungstyp})",
        _bewertungstyp_hint(excerpt.bewertungstyp),
        "",
        "Prüf-Items (item_code | Aspekt | Anforderung | Hilfe | Nachweis-Hinweis):",
    ]
    for it in excerpt.items:
        lines.append(
            f"- {it['item_code']} | {it['aspect_title']} | {it['text']} | "
            f"{it['help_text']} | {it['evidence_hint']}"
        )
    return "\n".join(lines)


def _system_blocks(mode: str, excerpt: CatalogExcerpt, facts_ctx: dict) -> list[dict]:
    """System-Blöcke mit cache_control auf dem stabilen Prefix (Caching, §6.4).

    System-Prompt + Katalog-Auszug + Facts-Kontext ändern sich innerhalb einer
    Session nicht → cache_control:ephemeral → ab Turn 2 Cache-Read.
    """
    stable = (
        _system_prompt(mode)
        + "\n\n"
        + _catalog_text(excerpt)
        + "\n\nEINRICHTUNGS-KONTEXT (facts, PII-frei):\n"
        + _facts_context_text(facts_ctx)
    )
    return [{"type": "text", "text": stable, "cache_control": {"type": "ephemeral"}}]


# JSON-Schema der erzwungenen Tool-Antwort (Spec §6.2). Robustes Parsing, kein
# freier Text. naechste_frage immer; bewertung/begruendung nur beim Bewerten.
_TURN_SCHEMA = {
    "type": "object",
    "properties": {
        "naechste_frage": {
            "type": "string",
            "description": "Die nächste prüfungstypische Fachfrage (oder leer am Ende).",
        },
        "frage_item_code": {
            "type": "string",
            "description": "item_code aus dem Auszug, auf das sich die Frage bezieht.",
        },
        "bewertung": {
            "type": "string",
            "enum": ["A", "B", "C", "D", "binaer_ja", "binaer_nein", "freitext", "offen"],
            "description": "Bewertung der vorigen Antwort (nur wenn eine Antwort vorlag).",
        },
        "begruendung": {
            "type": "string",
            "description": "Begründung mit konkretem Soll-Bezug (mind. ein item_code).",
        },
        "quelle_item_code": {
            "type": "string",
            "description": "item_code, auf den sich die Bewertung stützt.",
        },
        "luecken": {"type": "array", "items": {"type": "string"}},
        "staerken": {"type": "array", "items": {"type": "string"}},
        "ende": {
            "type": "boolean",
            "description": "true, wenn das Gespräch beendet werden soll.",
        },
    },
    "required": ["naechste_frage"],
}


# ── Grounding- + Anti-Falsch-grün-Guards ──────────────────────────────────────


def _validate_grounding(result: dict, excerpt: CatalogExcerpt) -> None:
    """Stellt sicher, dass referenzierte item_codes im geladenen Auszug existieren.

    Halluzinations-Guard (§10): ein erfundener item_code → der Bezug wird verworfen
    (auf None gesetzt), statt der UI eine nicht belegbare Quelle vorzugaukeln.
    """
    valid = excerpt.item_codes
    for key in ("frage_item_code", "quelle_item_code"):
        code = result.get(key)
        if code and code not in valid:
            result[key] = None


def is_evasive(answer: str | None) -> bool:
    """True für leere/ausweichende Antworten (konservativ, §10/§12)."""
    if not answer:
        return True
    text = answer.strip().lower()
    if len(text) < _MIN_ANSWER_CHARS:
        return True
    return any(p in text for p in _EVASIVE_PATTERNS)


def _guard_against_false_green(result: dict, answer: str | None, bewertungstyp: str) -> dict:
    """Verhindert ein falsches „grün" bei leerer/ausweichender Antwort (§10/§12).

    Eine evasive Antwort darf NIE A/B oder 'binaer_ja' erhalten → Downgrade auf
    'offen' (bei binär: 'binaer_nein'). Greift unabhängig von der KI-Einstufung,
    also auch dann, wenn die KI gemockt/fehlerhaft ein „A" liefert.
    """
    bewertung = result.get("bewertung")
    if is_evasive(answer):
        if bewertungstyp == "binaer":
            result["bewertung"] = "binaer_nein"
        elif bewertungstyp == "freitext":
            result["bewertung"] = "freitext"
        else:
            result["bewertung"] = "offen"
        result.setdefault("begruendung", "")
        hinweis = (
            "Die Antwort war leer oder ausweichend — daher konservativ "
            "eingestuft (kein A/B/Ja)."
        )
        result["begruendung"] = (result["begruendung"] + " " + hinweis).strip()
        result.setdefault("luecken", [])
        if hinweis not in result["luecken"]:
            result["luecken"].append("Antwort unvollständig/ausweichend")
    return result


def _normalize_bewertung(bewertung: str | None, bewertungstyp: str) -> str | None:
    """Stellt sicher, dass die Bewertung zum Bewertungstyp des Aspekts passt.

    ABCD-Aspekt darf kein 'binaer_*'/'freitext' tragen (→ 'offen'); binär darf kein
    A/B/C/D tragen (→ 'offen'); freitext-Aspekt ist immer 'freitext'.
    """
    if bewertung is None:
        return None
    if bewertungstyp == "freitext":
        return "freitext"
    if bewertungstyp == "binaer":
        return bewertung if bewertung in ("binaer_ja", "binaer_nein", "offen") else "offen"
    # ABCD
    return bewertung if bewertung in ("A", "B", "C", "D", "offen") else "offen"


# ── Session-Orchestrierung ────────────────────────────────────────────────────


def _conversation_messages(turns: list[FachgespraechTurn], pending_answer: str | None) -> list[dict]:
    """Baut den Anthropic-Message-Verlauf aus den bisherigen Turns.

    KI-Frage → assistant; Fachkraft-Antwort → user. Der letzte (offene) Turn trägt
    die gerade gegebene ``pending_answer``.
    """
    messages: list[dict] = []
    for t in turns:
        messages.append({"role": "assistant", "content": t.frage})
        ans = t.antwort if t.antwort is not None else (pending_answer if t is turns[-1] else None)
        if ans is not None:
            messages.append({"role": "user", "content": ans})
    return messages


def _ask_model(
    *,
    mode: str,
    excerpt: CatalogExcerpt,
    facts_ctx: dict,
    history_messages: list[dict],
    instruction: str,
    answer_for_guard: str | None,
) -> dict:
    """Ein KI-Aufruf: stellt die nächste Frage / bewertet die letzte Antwort.

    Führt anschließend Grounding-Validierung, Bewertungstyp-Normalisierung und den
    Anti-Falsch-grün-Guard aus, bevor das Ergebnis zurückgeht.
    """
    system_blocks = _system_blocks(mode, excerpt, facts_ctx)
    messages = list(history_messages) + [{"role": "user", "content": instruction}]
    result = ki_service.chat_structured(
        system_blocks=system_blocks,
        messages=messages,
        schema=_TURN_SCHEMA,
        tool_name="fachgespraech_turn",
    )
    return _post_process(result, excerpt, answer_for_guard)


def _post_process(result: dict, excerpt: CatalogExcerpt, answer_for_guard: str | None) -> dict:
    """Server-seitige Guards auf eine rohe KI-Antwort anwenden (auch test-nutzbar)."""
    _validate_grounding(result, excerpt)
    if result.get("bewertung") is not None:
        result["bewertung"] = _normalize_bewertung(result.get("bewertung"), excerpt.bewertungstyp)
        result = _guard_against_false_green(result, answer_for_guard, excerpt.bewertungstyp)
    return result


def start_session(
    db: Session,
    *,
    org_id: int,
    user_id: int | None,
    pruefteil: str,
    qb_key: str,
    mode: str,
) -> tuple[FachgespraechSession, FachgespraechTurn]:
    """Startet eine Session: friert facts_snapshot ein und liefert die erste Frage.

    503, wenn kein API-Key gesetzt ist (echtes 503, kein Stub-Gespräch, §5/§8).
    """
    if mode not in MODES:
        raise HTTPException(status_code=422, detail="Ungültiger Modus.")
    if not ki_service.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Der Fachgespräch-Simulator ist derzeit nicht verfügbar.",
        )

    excerpt = load_catalog_excerpt(db, pruefteil, qb_key)
    facts_ctx = build_facts_context(db, org_id)

    session = FachgespraechSession(
        org_id=org_id,
        created_by_user_id=user_id,
        pruefteil=pruefteil,
        qb_key=qb_key,
        mode=mode,
        status="laufend",
        facts_snapshot={
            "facts": facts_ctx,
            "item_codes": sorted(excerpt.item_codes),
            "bewertungstyp": excerpt.bewertungstyp,
        },
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    result = _ask_model(
        mode=mode,
        excerpt=excerpt,
        facts_ctx=facts_ctx,
        history_messages=[],
        instruction=(
            "Beginne das Fachgespräch. Stelle die erste prüfungstypische Frage zu "
            "diesem QB. Setze frage_item_code auf den passenden item_code aus dem "
            "Auszug. Gib noch keine Bewertung ab."
        ),
        answer_for_guard=None,
    )

    turn = FachgespraechTurn(
        session_id=session.id,
        seq=1,
        item_code=result.get("frage_item_code"),
        frage=result.get("naechste_frage") or "",
    )
    db.add(turn)
    db.commit()
    db.refresh(turn)
    return session, turn


def submit_answer(
    db: Session,
    *,
    session: FachgespraechSession,
    answer: str,
) -> tuple[FachgespraechTurn, FachgespraechTurn | None]:
    """Bewertet die Antwort zum offenen Turn und liefert die nächste Frage (oder None).

    Gibt (bewerteter_turn, naechster_turn|None) zurück. Schreibt NIE nach
    readiness_*/org_facts (reiner Übungs-Indikator).
    """
    if session.status != "laufend":
        raise HTTPException(status_code=409, detail="Session ist nicht mehr aktiv.")
    if not ki_service.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Der Fachgespräch-Simulator ist derzeit nicht verfügbar.",
        )

    turns = (
        db.query(FachgespraechTurn)
        .filter(FachgespraechTurn.session_id == session.id)
        .order_by(FachgespraechTurn.seq)
        .all()
    )
    open_turn = next((t for t in turns if t.antwort is None), None)
    if open_turn is None:
        raise HTTPException(status_code=409, detail="Kein offener Turn zu beantworten.")

    excerpt = load_catalog_excerpt(db, session.pruefteil, session.qb_key)
    facts_ctx = (session.facts_snapshot or {}).get("facts", {})

    history = _conversation_messages(turns, pending_answer=answer)

    answered_count = sum(1 for t in turns if t.antwort is not None) + 1
    should_end = answered_count >= MAX_TURNS
    end_hint = (
        " Dies war die letzte Frage — setze ende=true und stelle keine neue Frage."
        if should_end
        else " Stelle danach die nächste prüfungstypische Frage (frage_item_code setzen)."
    )

    result = _ask_model(
        mode=session.mode,
        excerpt=excerpt,
        facts_ctx=facts_ctx,
        history_messages=history,
        instruction=(
            "Bewerte die letzte Antwort der Fachkraft streng nach dem Auszug "
            "(Felder: bewertung, begruendung, quelle_item_code, luecken, staerken)."
            + end_hint
        ),
        answer_for_guard=answer,
    )

    # Bewerteten Turn persistieren.
    open_turn.antwort = answer
    open_turn.bewertung = result.get("bewertung")
    open_turn.feedback = result.get("begruendung")
    open_turn.feedback_json = {
        "luecken": result.get("luecken") or [],
        "staerken": result.get("staerken") or [],
        "quelle_item_code": result.get("quelle_item_code"),
        "disclaimer": DISCLAIMER,
    }
    db.add(open_turn)

    next_turn: FachgespraechTurn | None = None
    ki_ends = bool(result.get("ende"))
    next_frage = (result.get("naechste_frage") or "").strip()
    # Mindestens MIN_TURNS Fragen: ein vorzeitiges Ende vor MIN_TURNS wird ignoriert.
    if (not should_end) and next_frage and not (ki_ends and answered_count >= MIN_TURNS):
        next_turn = FachgespraechTurn(
            session_id=session.id,
            seq=open_turn.seq + 1,
            item_code=result.get("frage_item_code"),
            frage=next_frage,
        )
        db.add(next_turn)

    db.commit()
    db.refresh(open_turn)
    if next_turn is not None:
        db.refresh(next_turn)
    return open_turn, next_turn


def finish_session(db: Session, *, session: FachgespraechSession) -> dict:
    """Beendet die Session und erzeugt summary_json (Auswertung + Empfehlungen).

    Reine Aggregation der Übungs-Turns — KEIN Readiness-Signal, kein „bestanden".
    """
    from datetime import datetime

    turns = (
        db.query(FachgespraechTurn)
        .filter(FachgespraechTurn.session_id == session.id)
        .order_by(FachgespraechTurn.seq)
        .all()
    )
    verteilung: dict[str, int] = {}
    luecken: list[str] = []
    for t in turns:
        if t.bewertung:
            verteilung[t.bewertung] = verteilung.get(t.bewertung, 0) + 1
        for l in (t.feedback_json or {}).get("luecken", []) or []:
            if l not in luecken:
                luecken.append(l)

    summary = {
        "qb_key": session.qb_key,
        "turns_total": len(turns),
        "turns_beantwortet": sum(1 for t in turns if t.antwort is not None),
        "verteilung": verteilung,
        "top_luecken": luecken[:5],
        "empfehlung": (
            "Vertiefen Sie die als Lücke markierten Punkte und üben Sie das "
            "Fachgespräch erneut. Nutzen Sie die passenden Dokumentvorlagen im "
            "Bereich Dokumente & Mappe."
        ),
        "disclaimer": DISCLAIMER,
    }
    session.summary_json = summary
    session.status = "abgeschlossen"
    session.closed_at = datetime.utcnow()
    db.add(session)
    db.commit()
    db.refresh(session)
    return summary
