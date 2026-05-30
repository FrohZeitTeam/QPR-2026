"""ki_actions_service — KI-getriebene konkrete Maßnahmen je Readiness-Lücke (Issue #228).

Heute liefert die Lücken-Ansicht zwar passende Dokument-Vorlagen, aber keine
auf die konkrete Situation der Org zugeschnittenen Schritte. Dieser Service
ergänzt das: für eine Lücke (Prüfpunkt mit unzureichender Antwort) erzeugt
Claude 3 konkrete, umsetzbare Maßnahmen — mit Titel, Detail, Aufwand und ggf.
Verweis auf eine passende Dokument-Vorlage.

Verbindliche Gates (analog Fachgespräch-Service §10/§12):

  * RAG-Grounding NUR auf den Katalog-Auszug der Lücke (item_code, Frage, Hilfe,
    Nachweis-Hinweis) + Org-Profil-Kontext (PII-Allowlist: Prüfteil, Leistungen,
    Personal-Aggregat). KEINE personenbezogenen Daten versorgter Personen.
  * Cache 7 Tage: gleiche Lücken-Signatur ⇒ gleicher Vorschlag, ohne neuen
    KI-Call. Signatur enthält NUR DSGVO-unkritische Merkmale.
  * Graceful Degradation ohne API-Key: leere Liste + Hinweis, KEIN 5xx. Die UI
    fällt auf die bestehenden statischen Vorlagen-Aktionen zurück. So bleibt die
    Lücken-Liste auch ohne KI nutzbar — Lock-in-frei und Audit-tauglich.
  * Anti-Halluzination: jeder Vorschlag wird auf Mindestlänge geprüft; KI-Roh-
    Antworten ohne Aktionen → leere Liste + Hinweis (kein „grünes" Bullet).
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.checklist import ChecklistAspect
from app.models.ki_action_suggestion import KiActionSuggestion
from app.repositories import (
    checklist_repository,
    readiness_repository,
)
from app.repositories.organization_repository import get_organization_by_id
from app.services import facts_service, ki_service

log = logging.getLogger(__name__)

# ── Caching-Vertrag ───────────────────────────────────────────────────────────

CACHE_TTL_DAYS = 7
"""Lebensdauer eines Cache-Eintrags in Tagen. Älter ⇒ wird als Cache-Miss
behandelt und neu erzeugt (alte Zeile bleibt vorerst stehen — ein periodischer
Purge ist trivial nachrüstbar, falls die Tabelle wächst)."""

# Maximale Anzahl Vorschläge, die wir an die UI weiterreichen. Auch wenn die KI
# mehr liefert: 3 reicht, alles Weitere verlässt den umsetzbaren Aktionshorizont.
MAX_ACTIONS = 3

# Mindestlänge eines Titels/Details, damit der Vorschlag als „verwertbar" gilt
# (Halluzinations-Guard gegen leere/„Tu was Gutes"-Vorschläge).
_MIN_TITLE_CHARS = 6
_MIN_DETAIL_CHARS = 20

# PII-sichere Allowlist der fact_keys, die in den Org-Kontextblock fließen
# dürfen. Bewusst eng (analog fachgespraech_service): einrichtungsbezogenes
# Profil (Prüfteil, Leistungen, Personal-Aggregat) — KEINE Kontakt-PII, kein
# Klarname versorgter Personen (DSGVO).
_FACTS_CONTEXT_KEYS: tuple[str, ...] = (
    "org.pruefteil",
    "leistung.aki",
    "leistung.phkp",
    "staff.count",
    "staff.functions",
    "staff.qualifications",
    "org.pflegesoftware",
)

# Hinweis für die UI, wenn KI deaktiviert ist (sichtbar im JSON).
_NO_KI_HINT = (
    "KI-gestützte Maßnahmenvorschläge sind in dieser Umgebung nicht aktiviert. "
    "Bitte nutzen Sie die statischen Vorlagen-Aktionen unter der Lücke."
)


# ── Datentypen ────────────────────────────────────────────────────────────────


@dataclass
class GapContext:
    """Was eine Lücke für den KI-Prompt eindeutig beschreibt.

    Bewusst kompakt: nur Felder, die für die Maßnahmenfindung relevant sind.
    Insbesondere fließt KEIN Klarname und keine Kontakt-PII ein.
    """

    item_code: str
    item_text: str
    help_text: str
    evidence_hint: str
    aspect_title: str
    qb_key: str
    bewertungstyp: str
    answer_signal: str  # normalisiertes „rot/gelb"-Signal (C/D/offen/nein/…)
    answer_note: str | None
    pruefteil: str


# ── Antwort-Signal → Lücken-Klasse ────────────────────────────────────────────


def _normalize_answer_signal(status: str | None, bewertungstyp: str) -> str:
    """Bildet den rohen Status auf ein stabiles Signal ab.

    Pendant zu ``readiness_service._normalize_status`` für Cache-Zwecke: für die
    Signatur reicht es zu wissen „Defizit mit/ohne Risiko/leer", nicht der
    Buchstabe. Damit ist der Cache zwischen ABCD- und Legacy-Antworten teilbar.
    """
    if status is None:
        return "offen"
    s = status.strip().lower()
    if bewertungstyp == "ABCD":
        if s in ("d", "negative_folgen"):
            return "D"
        if s in ("c",):
            return "C"
        if s in ("b", "teilweise"):
            return "B"
        if s in ("offen",):
            return "offen"
        return s
    if bewertungstyp == "binaer":
        if s in ("nein",):
            return "nein"
        if s in ("offen",):
            return "offen"
        return s
    return s


def _facts_signature(facts_ctx: dict[str, Any]) -> str:
    """PII-sicheres, deterministisches Profil der Einrichtung für die Cache-Signatur.

    Extrahiert genau die Dimensionen, die der Prompt unter ``EINRICHTUNGS-KONTEXT``
    injiziert — und zwar so, dass

      * **kein** exakter Personalbestand (Personalstärke nur als Bin),
      * **kein** Klarname von Mitarbeitenden (functions nur als sha256-Hash),
      * **keine** Org-ID (Orgs mit gleichem Profil teilen den Cache)

    in die Signatur fließen. Der Rückgabewert ist ein kurzer, deterministischer
    String der Form ``<bucket>:<funcs8>:<leist8>:<software>``, der direkt in den
    ``_gap_signature``-Hash gemischt wird.
    """
    # Personalstärke in grobe Bins — schützt vor Reverse-Identification kleiner
    # Pflegedienste anhand exakter Mitarbeiterzahl.
    try:
        count = int(facts_ctx.get("staff.count") or 0)
    except (TypeError, ValueError):
        count = 0
    if count <= 0:
        bucket = "0"
    elif count <= 5:
        bucket = "1-5"
    elif count <= 15:
        bucket = "6-15"
    elif count <= 30:
        bucket = "16-30"
    else:
        bucket = "31+"

    # Funktionen sortiert hashen — Reihenfolge im Input darf die Signatur nicht
    # verändern; volle Liste ginge mit PII-Risiko (z. B. seltene Rollen-Strings)
    # in den Hash. Stattdessen: sha256, erste 8 Hex-Zeichen.
    funcs = facts_ctx.get("staff.functions") or []
    if not isinstance(funcs, (list, tuple)):
        funcs = []
    funcs_joined = "|".join(sorted(str(f) for f in funcs))
    funcs_hash = hashlib.sha256(funcs_joined.encode("utf-8")).hexdigest()[:8]

    # Leistungs-Keys (leistung.aki/phkp/…): sortierte (key, bool)-Liste hashen.
    leist_pairs = sorted(
        (k, bool(v)) for k, v in facts_ctx.items() if k.startswith("leistung.")
    )
    leist_joined = "|".join(f"{k}={int(v)}" for k, v in leist_pairs)
    leist_hash = hashlib.sha256(leist_joined.encode("utf-8")).hexdigest()[:8]

    # Pflegesoftware: kleingeschrieben — gleiche Software, geteilter Cache.
    software_raw = facts_ctx.get("org.pflegesoftware")
    software = str(software_raw).strip().lower() if software_raw else ""

    return f"{bucket}:{funcs_hash}:{leist_hash}:{software}"


def _gap_signature(
    item_code: str,
    answer_signal: str,
    pruefteil: str,
    facts_ctx: dict[str, Any] | None = None,
) -> str:
    """Stabiler Hash über die Dimensionen, die die Maßnahmen bestimmen.

    Cache pro Einrichtungs-Profil — zwei Orgs mit gleichem Profil
    (Prüfteil, Personalstärke-Bin, Funktionen-Hash, Leistungen, Pflegesoftware)
    teilen den Cache; unterschiedliche Profile bekommen unterschiedliche
    Vorschläge. Bewusst weiterhin KEINE org_id im Hash — der Vorschlag ist
    PII-frei und über Orgs gleichen Profils generalisierbar. Issue #241.
    """
    facts_sig = _facts_signature(facts_ctx or {})
    raw = f"{item_code}|{answer_signal}|{pruefteil}|{facts_sig}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


# ── Cache-Layer ───────────────────────────────────────────────────────────────


def _cache_get(db: Session, signature: str) -> dict | None:
    """Liefert ``suggestions_json`` aus dem Cache, falls nicht abgelaufen."""
    row = (
        db.query(KiActionSuggestion)
        .filter(KiActionSuggestion.gap_signature == signature)
        .one_or_none()
    )
    if row is None:
        return None
    if row.created_at < datetime.utcnow() - timedelta(days=CACHE_TTL_DAYS):
        return None  # abgelaufen → wie Cache-Miss behandelt; alte Zeile bleibt
    return dict(row.suggestions_json or {})


def _cache_put(db: Session, signature: str, payload: dict) -> None:
    """Persistiert/überschreibt das Cache-Ergebnis (UPSERT-äquivalent)."""
    existing = (
        db.query(KiActionSuggestion)
        .filter(KiActionSuggestion.gap_signature == signature)
        .one_or_none()
    )
    if existing is None:
        row = KiActionSuggestion(
            gap_signature=signature,
            suggestions_json=payload,
            created_at=datetime.utcnow(),
        )
        db.add(row)
    else:
        existing.suggestions_json = payload
        existing.created_at = datetime.utcnow()
    db.commit()


# ── Prompt-Bau ────────────────────────────────────────────────────────────────


_SYSTEM_PROMPT = (
    "Du bist Berater:in für Qualitätsmanagement in der ambulanten Pflege und "
    "Betreuung (SGB XI / SGB V) und unterstützt Pflegedienste bei der "
    "Vorbereitung auf die QPR-Prüfung 2026.\n\n"
    "Deine Aufgabe: Für eine konkrete Lücke (ein als 'nicht erfüllt' oder "
    "'offen' eingestufter Prüfpunkt) drei konkrete, umsetzbare Maßnahmen "
    "vorschlagen — sortiert nach Wirkung/Aufwand-Verhältnis.\n\n"
    "STRIKTE REGELN:\n"
    "1. Jede Maßnahme MUSS sich auf den mitgelieferten Prüfpunkt (item_code) "
    "beziehen. Erfinde KEINE Paragraphen/Fristen/Normen aus Weltwissen.\n"
    "2. Maßnahmen sind konkret und umsetzbar (kein 'Tun Sie mehr für die "
    "Qualität'). Jede Maßnahme: kurzer Titel + 2–4 Sätze Detail.\n"
    "3. Gib für jede Maßnahme einen groben Aufwand an: 'gering' (< 1 Std.), "
    "'mittel' (halber Tag), 'hoch' (1+ Tag).\n"
    "4. Wenn eine passende Dokument-Vorlage offensichtlich hilft (z. B. "
    "Verfahrensanweisung, Schulungskonzept, Dienstplan), nenne sie kurz unter "
    "'links_to_template' — sonst leer lassen.\n"
    "5. Verwende KEINE Klarnamen und keine personenbezogenen Daten versorgter "
    "Personen — nur generische Beschreibungen.\n"
    "6. Sprache: Deutsch, Anrede 'Sie'. Sachlich, prüfungstauglich, keine "
    "Marketing-Sprache."
)


# JSON-Schema der erzwungenen Tool-Antwort (Robustes Parsing, kein freier Text).
_ACTIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "actions": {
            "type": "array",
            "minItems": 1,
            "maxItems": MAX_ACTIONS,
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Kurzer Aktions-Titel (max. ~80 Zeichen).",
                    },
                    "detail": {
                        "type": "string",
                        "description": "2–4 Sätze, konkret und umsetzbar.",
                    },
                    "effort_estimate": {
                        "type": "string",
                        "enum": ["gering", "mittel", "hoch"],
                        "description": "Grober Aufwand zur Umsetzung.",
                    },
                    "links_to_template": {
                        "type": "string",
                        "description": "Optionaler Hinweis auf eine passende "
                        "Dokumentvorlage (Stichwort/Slug). Leer = keine.",
                    },
                },
                "required": ["title", "detail", "effort_estimate"],
            },
        }
    },
    "required": ["actions"],
}


def _build_org_facts_context(db: Session, org_id: int) -> dict[str, Any]:
    """Kompakter, PII-sicherer Org-Kontextblock (Allowlist-Keys)."""
    try:
        facts = facts_service.build_facts(db, org_id)
    except Exception:  # pragma: no cover — defensiv: KI-Antwort darf nicht hieran sterben
        log.exception("ki_actions: build_facts fehlgeschlagen, fahre ohne Org-Kontext fort")
        return {}
    out: dict[str, Any] = {}
    for key in _FACTS_CONTEXT_KEYS:
        if facts.has(key):
            out[key] = facts.get(key)
    return out


def _render_org_facts(facts_ctx: dict[str, Any]) -> str:
    if not facts_ctx:
        return "(kein einrichtungsspezifischer Kontext verfügbar)"
    return "\n".join(f"- {k}: {v}" for k, v in sorted(facts_ctx.items()))


def _user_prompt(gap: GapContext, facts_ctx: dict[str, Any]) -> str:
    """Variability-Teil des Prompts (Lücken-Kontext + Org-Profil)."""
    return (
        "LÜCKEN-KONTEXT (Prüfpunkt aus QPR-Katalog):\n"
        f"- Prüfteil: {gap.pruefteil}\n"
        f"- QB: {gap.qb_key}\n"
        f"- Aspekt: {gap.aspect_title}\n"
        f"- item_code: {gap.item_code}\n"
        f"- Bewertungstyp: {gap.bewertungstyp}\n"
        f"- Anforderung: {gap.item_text}\n"
        f"- Hilfe: {gap.help_text or '(keine)'}\n"
        f"- Erwarteter Nachweis: {gap.evidence_hint or '(keiner hinterlegt)'}\n"
        f"- Aktuelle Einstufung: {gap.answer_signal}\n"
        f"- Notiz der Einrichtung: {gap.answer_note or '(keine)'}\n\n"
        "EINRICHTUNGS-KONTEXT (Profil, PII-frei):\n"
        f"{_render_org_facts(facts_ctx)}\n\n"
        "Erzeuge nun 3 konkrete Maßnahmen über das Tool 'ki_actions'. "
        "Jede Maßnahme bezieht sich auf diesen Prüfpunkt."
    )


# ── KI-Aufruf + Bereinigung ───────────────────────────────────────────────────


def _sanitize_action(raw: Any) -> dict | None:
    """Validiert eine einzelne Maßnahme (Halluzinations-/Leerlauf-Guard)."""
    if not isinstance(raw, dict):
        return None
    title = (raw.get("title") or "").strip()
    detail = (raw.get("detail") or "").strip()
    effort = (raw.get("effort_estimate") or "").strip().lower() or "mittel"
    link = (raw.get("links_to_template") or "").strip() or None
    if len(title) < _MIN_TITLE_CHARS or len(detail) < _MIN_DETAIL_CHARS:
        return None
    if effort not in ("gering", "mittel", "hoch"):
        effort = "mittel"
    return {
        "title": title,
        "detail": detail,
        "effort_estimate": effort,
        "links_to_template": link,
    }


def _sanitize_response(raw: dict) -> list[dict]:
    """Filtert leere/unbrauchbare Vorschläge weg und kappt auf MAX_ACTIONS."""
    actions = raw.get("actions") if isinstance(raw, dict) else None
    if not isinstance(actions, list):
        return []
    clean: list[dict] = []
    for a in actions:
        norm = _sanitize_action(a)
        if norm is not None:
            clean.append(norm)
        if len(clean) >= MAX_ACTIONS:
            break
    return clean


def _call_ki(gap: GapContext, facts_ctx: dict[str, Any]) -> list[dict]:
    """Ein KI-Aufruf via ki_service.chat_structured. Wirft 502/503 weiter."""
    system_blocks = [
        {
            "type": "text",
            "text": _SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }
    ]
    messages = [{"role": "user", "content": _user_prompt(gap, facts_ctx)}]
    raw = ki_service.chat_structured(
        system_blocks=system_blocks,
        messages=messages,
        schema=_ACTIONS_SCHEMA,
        tool_name="ki_actions",
    )
    return _sanitize_response(raw)


# ── Gap-Auflösung ────────────────────────────────────────────────────────────


def _resolve_gap(
    db: Session, org_id: int, assessment_id: int, gap_id: str
) -> GapContext:
    """Lädt den Lücken-Kontext (Prüfpunkt + Antwort) anhand item_code ODER item_id.

    ``gap_id`` ist bewusst tolerant: die GapsResponse exponiert ``item_id`` als
    primären Schlüssel — aber für Bookmarks/Links ist der ``item_code``
    (z. B. ``QB1.1.1``) handlicher. Beides wird hier akzeptiert.

    Wirft 404, wenn der Prüfpunkt im Katalog des Assessments nicht existiert.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment nicht gefunden")

    org = get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organisation nicht gefunden")
    pruefteil = getattr(org, "pruefteil", "1a") or "1a"

    tree = checklist_repository.get_tree(db, assessment.version_id)

    item_obj = None
    aspect_obj: ChecklistAspect | None = None
    for aspect in tree:
        for it in aspect._items:
            if str(it.id) == str(gap_id) or it.item_code == gap_id:
                item_obj = it
                aspect_obj = aspect
                break
        if item_obj is not None:
            break

    if item_obj is None or aspect_obj is None:
        raise HTTPException(status_code=404, detail="Prüfpunkt nicht gefunden")

    bewertungstyp = getattr(aspect_obj, "bewertungstyp", "ABCD") or "ABCD"
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    ans = next((a for a in answers if a.item_id == item_obj.id), None)

    return GapContext(
        item_code=item_obj.item_code,
        item_text=item_obj.text or "",
        help_text=item_obj.help_text or "",
        evidence_hint=item_obj.evidence_hint or "",
        aspect_title=aspect_obj.aspect_title or "",
        qb_key=aspect_obj.qb_key or "",
        bewertungstyp=bewertungstyp,
        answer_signal=_normalize_answer_signal(
            getattr(ans, "status", None), bewertungstyp
        ),
        answer_note=getattr(ans, "note", None) if ans else None,
        pruefteil=pruefteil,
    )


# ── Öffentliche API ───────────────────────────────────────────────────────────


def suggest_actions_for_gap(
    db: Session,
    *,
    org_id: int,
    assessment_id: int,
    gap_id: str,
    force_refresh: bool = False,
) -> dict:
    """Liefert (gecachte) KI-Maßnahmen zu einer konkreten Lücke.

    Return-Schema (auch ohne KI stabil):
        {
            "item_code": str,
            "actions": [{title, detail, effort_estimate, links_to_template?}, ...],
            "cached": bool,
            "ki_enabled": bool,
            "hint": str | None,
        }

    Verhalten:
        * KI deaktiviert (kein API-Key) ⇒ leere ``actions`` + ``hint``-Text.
          Der Aufrufer (Endpoint) bekommt 200, die UI fällt auf statische
          Vorlagen-Aktionen zurück. Bewusst kein 503, damit die Lücken-Liste
          auch ohne KI uneingeschränkt nutzbar bleibt.
        * Cache-Hit (≤ 7 Tage) ⇒ keine KI-Anfrage, ``cached=True``.
        * Cache-Miss/Refresh ⇒ KI-Aufruf, Ergebnis wird im Cache abgelegt.
        * KI liefert nichts Verwertbares ⇒ leere ``actions`` + ``hint``-Text.
          Wir cachen das NICHT (sonst friert ein Pech-Fall ein), sondern lassen
          den nächsten Aufruf neu fragen.
    """
    gap = _resolve_gap(db, org_id, assessment_id, gap_id)

    # facts_ctx VOR der Signatur ermitteln — der Cache-Key hängt vom
    # Einrichtungs-Profil ab (Issue #241). Bei deaktivierter KI bleibt der
    # Cache-Hit auf historische Einträge gleichen Profils möglich.
    facts_ctx = _build_org_facts_context(db, org_id)
    signature = _gap_signature(
        gap.item_code, gap.answer_signal, gap.pruefteil, facts_ctx
    )
    ki_enabled = ki_service.is_configured()

    # Cache-Read (auch bei deaktivierter KI sinnvoll, falls historische Einträge
    # vorliegen — die Daten sind generisch und über Orgs gleichen Profils gültig).
    if not force_refresh:
        cached = _cache_get(db, signature)
        if cached is not None:
            return {
                "item_code": gap.item_code,
                "actions": cached.get("actions", []),
                "cached": True,
                "ki_enabled": ki_enabled,
                "hint": cached.get("hint"),
            }

    if not ki_enabled:
        # Graceful Degradation: kein 503, sondern leere Liste + Hinweis.
        return {
            "item_code": gap.item_code,
            "actions": [],
            "cached": False,
            "ki_enabled": False,
            "hint": _NO_KI_HINT,
        }

    try:
        actions = _call_ki(gap, facts_ctx)
    except HTTPException:
        # KI-Service-Fehler (502/503) durchreichen — der Endpoint mappt das in
        # eine Fehlerantwort. Wir cachen Fehler NICHT.
        raise
    except Exception:  # pragma: no cover — letzte Verteidigungslinie
        log.exception("ki_actions: unerwarteter KI-Fehler für %s", gap.item_code)
        return {
            "item_code": gap.item_code,
            "actions": [],
            "cached": False,
            "ki_enabled": True,
            "hint": "KI-Maßnahmen konnten nicht erzeugt werden. Bitte später erneut versuchen.",
        }

    if not actions:
        # Nichts Verwertbares — NICHT cachen (Pech-Fall einfrieren).
        return {
            "item_code": gap.item_code,
            "actions": [],
            "cached": False,
            "ki_enabled": True,
            "hint": "Für diese Lücke konnten keine konkreten Maßnahmen abgeleitet werden.",
        }

    payload = {"actions": actions, "hint": None}
    try:
        _cache_put(db, signature, payload)
    except Exception:  # pragma: no cover — Cache-Schreibfehler darf Antwort nicht brechen
        log.exception("ki_actions: Cache-Schreibfehler für %s", signature[:8])

    return {
        "item_code": gap.item_code,
        "actions": actions,
        "cached": False,
        "ki_enabled": True,
        "hint": None,
    }


__all__ = [
    "CACHE_TTL_DAYS",
    "MAX_ACTIONS",
    "GapContext",
    "suggest_actions_for_gap",
    # exportiert für Tests
    "_facts_signature",
    "_gap_signature",
    "_normalize_answer_signal",
    "_sanitize_response",
]
