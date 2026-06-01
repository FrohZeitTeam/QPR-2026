"""Conversational Q&A mit Tool-Use auf den Atlas (Issue #255).

Was das macht
-------------
User: „Was muss ich fuer Brandschutz tun?"
KI:   ruft via Anthropic-Tool-Use ``get_atlas_pflichten("brand")`` → bekommt
      Liste relevanter Pflichten der ORG (gefiltert via N1, org-scoped) →
      ruft ggf. ``get_pflicht_detail("P-051")`` → antwortet mit konkreten
      Pflichten + Quellen.

Warum Tool-Use statt RAG/Embedding-Search?
------------------------------------------
Der Atlas ist ein **strukturierter** Datenraum (YAML mit Quelle, Sanktion,
Frequenz, Cross-Refs). Tool-Use erzwingt, dass das Modell die echten Felder
nimmt — kein Halluzinieren von Paragrafen. Der System-Prompt verbietet das
Spekulieren explizit.

Stateful Loop
-------------
Anthropic kann pro Turn beliebig viele Tools aufrufen — wir reichen die
Tool-Results jeweils als ``tool_result``-Block zurueck und schleifen, bis
``stop_reason == "end_turn"``. Hard-Cap: ``_MAX_TOOL_ROUNDS`` Tool-Calls
pro User-Frage, damit ein Modell-Loop nicht das API-Budget der Org leert.

Tenant-Isolation
----------------
``org_id`` wird **im Service-Konstruktor** gebunden und ist in JEDEM Tool
fest verdrahtet. Das Modell kann keine org_id setzen — selbst wenn es das
in seinem Tool-Input versuchte, wuerde der Parameter ignoriert. So bleibt
das KI-Surface frei von Cross-Tenant-Risiken.
"""
from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.atlas import AtlasFilter, InferenceEngine
from app.core.settings import settings
from app.repositories import (
    chat_repository,
    org_pflicht_status_repository as status_repo,
)
from app.services.org_profil_builder import build_org_profil_from_db

logger = logging.getLogger(__name__)

# ── Rate-Limit ─────────────────────────────────────────────────────────────
RATE_LIMIT_MAX_PER_HOUR = 100
RATE_LIMIT_WINDOW = timedelta(hours=1)

# ── Tool-Use-Loop-Cap ─────────────────────────────────────────────────────
# 8 Runden reichen fuer „Liste filtern → 1-2 Details holen → Profil checken".
# Mehr deutet auf Modell-Loop hin → wir brechen ab und liefern was wir haben.
_MAX_TOOL_ROUNDS = 8

# ── History-Truncation ────────────────────────────────────────────────────
# Wir halten max. die letzten 20 Messages (~10 User + 10 Assistant) im Context.
# Bei laengeren Sessions ist aelterer Kontext fuer Compliance-Q&A selten wert
# das doppelte Token-Budget — Anthropic billed jede Message in jedem Turn.
# Ohne Cap waechst Token-Verbrauch + Latenz pro Turn quadratisch.
_MAX_HISTORY_MESSAGES = 20

# ── Anthropic-Konfig ──────────────────────────────────────────────────────
_SYSTEM_PROMPT = (
    "Du bist QM-Assistent fuer ambulante Pflegedienste. "
    "Nutze die Tools fuer faktische Antworten zu Compliance-Pflichten. "
    "Spekuliere nicht. "
    "Antworte auf Deutsch, kurz und konkret. "
    "Wenn du eine Pflicht nennst, gib die Pflicht-ID (z.B. P-051) und die "
    "Rechtsquelle (Gesetz/Paragraf) an, die du aus den Tool-Results gelesen "
    "hast. Wenn du etwas nicht aus den Tools belegen kannst, sag das offen — "
    "rate nicht und erfinde keine Pflicht-IDs. "
    "Wenn der User fragt 'Warum gilt das fuer mich?', 'Wo steht das?' oder "
    "warum eine Pflicht relevant ist, nutze get_pflicht_relevanz_grund VOR "
    "get_pflicht_detail — das Tool liefert den Inferenz-Trace (Geltungsbereich-"
    "Match + gematchte Wenn-Dann-Regel). "
    "Wenn der User nach dem Readiness-/QPR-Check fragt ('Wie stehe ich beim "
    "Readiness?', 'Was steht bei QB 5.2.1?', 'Erklaer mir QB X'), nutze "
    "get_readiness_status — mit question_code fuer ein einzelnes Item, ohne "
    "Argument fuer Score + Top-Gaps. "
    "Antwort-Format wenn du EINE konkrete Pflicht beschreibst: "
    "'Laut Atlas-Pflicht {id} aus {quelle.gesetz} §{quelle.paragraph}: "
    "{pflicht.beschreibung}. Sanktion: {sanktion}. Naechste Schritte: "
    "{inferenz[0].begruendung if vorhanden}.' "
    "WICHTIG (Entwurf-Disclaimer): Wenn das Tool-Result 'entwurf_disclaimer': "
    "true liefert ODER recherche_notiz den Hinweis 'manuell verifizieren' "
    "enthaelt, MUSST du am Ende deiner Antwort warnen: "
    "'Hinweis: diese Pflicht ist im Atlas noch im Entwurf-Status, bitte "
    "zusaetzlich juristisch pruefen.'"
)

_KEYWORD_LIMIT = 25  # Max Pflichten in list-Tool-Result (sonst zu viel Kontext)


# ─── Schemas der Tools (input_schema fuer Anthropic) ────────────────────────


def _tool_specs() -> list[dict[str, Any]]:
    return [
        {
            "name": "get_atlas_pflichten",
            "description": (
                "Liefert die fuer die Org relevanten Pflichten aus dem QM-Atlas. "
                "Optional kann ein Filter-String uebergeben werden (z.B. "
                "'brandschutz', 'hygiene', 'datenschutz') — es wird in Titel, "
                "Kategorie und Tags gesucht. Ohne Filter wird die komplette "
                "relevante Pflichten-Liste zurueckgegeben (gekappt auf "
                f"{_KEYWORD_LIMIT} Eintraege)."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "filter": {
                        "type": "string",
                        "description": "Volltext-Filter (lowercase Substring-Match).",
                    },
                },
                "required": [],
            },
        },
        {
            "name": "get_pflicht_detail",
            "description": (
                "Liefert das volle Detail einer Pflicht (Beschreibung, Quelle, "
                "Sanktion, Frequenz, Verantwortlich, Cross-Refs). Nutze diese "
                "Funktion, sobald du eine konkrete Pflicht-ID gefunden hast."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pflicht_id": {
                        "type": "string",
                        "description": "Pflicht-ID wie 'P-051'.",
                    },
                },
                "required": ["pflicht_id"],
            },
        },
        {
            "name": "get_org_profil",
            "description": (
                "Liefert das Stammdaten-Profil der Org (Rechtsform, Branche, "
                "Bundesland, Groesse, operative Felder wie BTM/Medizinprodukte). "
                "Hilfreich, wenn der User fragt 'Was gilt fuer mich?'."
            ),
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
        {
            "name": "get_pflicht_relevanz_grund",
            "description": (
                "Erklaert warum eine Atlas-Pflicht fuer die aktuelle Org gilt, "
                "mit Inferenz-Trace. Liefert (1) ob die Pflicht ueberhaupt im "
                "Geltungsbereich der Org liegt (Rechtsform/Groesse/Branche/"
                "Bundesland/Leistung), und (2) welche Wenn-Dann-Regel aus der "
                "Inferenz greift inkl. Status-Vorschlag und Begruendung. "
                "Nutze dieses Tool VOR get_pflicht_detail, wenn der User "
                "fragt 'Warum gilt das fuer mich?' oder 'Wo steht das?'."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pflicht_id": {
                        "type": "string",
                        "description": "Pflicht-ID wie 'P-051'.",
                    },
                },
                "required": ["pflicht_id"],
            },
        },
        {
            "name": "get_org_status",
            "description": (
                "Liefert den Org-Status einer einzelnen Pflicht ODER eine "
                "Uebersicht aller gespeicherten Status der Org (Aggregat-Counter). "
                "Verwende pflicht_id, wenn der User nach einer konkreten Pflicht "
                "fragt; lass es weg, wenn er nach dem Gesamt-Stand fragt."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pflicht_id": {"type": "string"},
                },
                "required": [],
            },
        },
        {
            "name": "get_readiness_status",
            "description": (
                "Liefert den Stand des QPR-Readiness-Checks der Org. Ohne "
                "Argumente: Gesamt-Ampel + Bearbeitungsstand-Score + Top-5 "
                "offene Gaps (Items mit C/D/nein/offen). Mit ``question_code`` "
                "(z.B. '5.2.1', 'QB5.2.1'): liefert das einzelne Readiness-"
                "Item inkl. aktueller Bewertung, Aspekt-Titel, QB-Schluessel "
                "und Hinweis (evidence_hint). Nutze dieses Tool wenn der User "
                "fragt 'Wie bin ich beim Readiness-Check?' oder 'Was steht "
                "bei QB 5.2.1?'."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "question_code": {
                        "type": "string",
                        "description": (
                            "Optional. Item-Code wie '5.2.1' oder QB-Aspekt-"
                            "Code wie 'QB5.2'. Wenn weggelassen, liefert das "
                            "Tool die Score-Uebersicht."
                        ),
                    },
                },
                "required": [],
            },
        },
    ]


# ─── Tool-Implementierungen ────────────────────────────────────────────────


@dataclass
class _ToolCallRecord:
    """Kompakte Repraesentation eines Tool-Calls fuer Persistenz/UI."""

    tool: str
    input: dict[str, Any]
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {"tool": self.tool, "input": self.input, "summary": self.summary}


@dataclass
class ChatService:
    """Stateful Helfer mit fest verdrahteter org_id — kein Cross-Tenant-Risiko."""

    db: Session
    org_id: int
    atlas_repo: Any  # AtlasRepository — nicht typisiert wg. Loader-Lazy-Import
    _tool_records: list[_ToolCallRecord] = field(default_factory=list)

    # ── Tool: get_atlas_pflichten ────────────────────────────────────────
    def _tool_get_atlas_pflichten(self, filter: str | None = None) -> dict[str, Any]:
        profil = build_org_profil_from_db(self.db, self.org_id)
        filt = AtlasFilter(self.atlas_repo)
        relevante = filt.relevante_pflichten(profil)

        f = (filter or "").strip().lower()
        items: list[dict[str, Any]] = []
        for fp in relevante:
            p = fp.pflicht
            extras = p.model_extra or {}
            tags = [t.lower() for t in (extras.get("tags") or [])]
            haystack = " ".join([
                p.titel.lower(), p.kategorie.lower(), " ".join(tags),
            ])
            if f and f not in haystack:
                continue
            items.append({
                "id": p.id,
                "titel": p.titel,
                "kategorie": p.kategorie,
                "tier": self.atlas_repo.get_tier(p.id),
            })

        total = len(items)
        items = items[:_KEYWORD_LIMIT]
        return {
            "filter": filter or None,
            "total": total,
            "items": items,
            "hinweis": (
                f"Liste auf {_KEYWORD_LIMIT} Eintraege gekappt — "
                "filtere praeziser fuer weitere."
                if total > _KEYWORD_LIMIT else None
            ),
        }

    # ── Tool: get_pflicht_detail ─────────────────────────────────────────
    def _tool_get_pflicht_detail(self, pflicht_id: str) -> dict[str, Any]:
        pflicht = self.atlas_repo.get(pflicht_id)
        if pflicht is None:
            return {"error": f"Pflicht-ID '{pflicht_id}' nicht im Atlas gefunden"}

        extras = pflicht.model_extra or {}
        quelle = pflicht.quelle.model_dump() if pflicht.quelle else {}
        nachweis = pflicht.pflicht.nachweis or {}
        pflicht_block = {
            "art": (
                pflicht.pflicht.art.value
                if hasattr(pflicht.pflicht.art, "value")
                else str(pflicht.pflicht.art)
            ),
            "beschreibung": pflicht.pflicht.beschreibung,
            "verantwortlich": list(pflicht.pflicht.verantwortlich or []),
            "frequenz": pflicht.pflicht.frequenz,
            # ACHTUNG: Atlas-Schema erlaubt erste_faelligkeit als String
            # (z.B. "binnen 72 Stunden") UND optional als ISO-date. Hart
            # .isoformat() crashed daher auf realen YAMLs → defensiver
            # Type-Check.
            "erste_faelligkeit": _safe_iso(pflicht.pflicht.erste_faelligkeit),
        }

        # Quelle defensiv: date-Felder via _safe_iso, Strings passieren durch.
        quelle_clean = {k: _safe_iso(v) for k, v in quelle.items()}

        # Inferenz: kompakte Liste {wenn, status_vorschlag, begruendung}
        inferenz_kompakt: list[dict[str, Any]] = []
        for regel in (pflicht.inferenz or []):
            wenn = regel.wenn if isinstance(regel.wenn, dict) else {}
            dann = regel.dann if isinstance(regel.dann, dict) else {}
            inferenz_kompakt.append({
                "wenn": wenn,
                "status_vorschlag": dann.get("status_vorschlag"),
                "begruendung": dann.get("begruendung"),
            })

        # recherche_notiz: Atlas-Reife-Hinweis (max 2000 chars). Wenn der
        # Text "manuell verifizieren" enthaelt, ist die Pflicht im Entwurf-
        # Status → Disclaimer-Flag fuer die KI.
        recherche_notiz_raw = extras.get("recherche_notiz")
        recherche_notiz: str | None = None
        entwurf_disclaimer = False
        if isinstance(recherche_notiz_raw, str) and recherche_notiz_raw.strip():
            recherche_notiz = recherche_notiz_raw[:2000]
            if "manuell verifizieren" in recherche_notiz_raw.lower():
                entwurf_disclaimer = True

        # md_qpr_aspekt: { betrifft: [...], pruefteil: [...] }
        md_qpr_raw = extras.get("md_qpr_aspekt") or {}
        md_qpr_aspekt = {
            "betrifft": list(md_qpr_raw.get("betrifft") or []),
            "pruefteil": list(md_qpr_raw.get("pruefteil") or []),
        } if isinstance(md_qpr_raw, dict) else None

        # cross_refs aufgeloest (mit Titel — falls Ziel im Atlas)
        cross_refs_resolved: list[dict[str, Any]] = []
        for ref_id in (pflicht.cross_refs or []):
            ziel = self.atlas_repo.get(ref_id)
            cross_refs_resolved.append({
                "id": ref_id,
                "titel": ziel.titel if ziel is not None else None,
            })

        # aufbewahrung_jahre kann auf nachweis.aufbewahrung_jahre liegen
        aufbewahrung_jahre = None
        if isinstance(nachweis, dict):
            aufbewahrung_jahre = nachweis.get("aufbewahrung_jahre")

        return {
            "id": pflicht.id,
            "titel": pflicht.titel,
            "kategorie": pflicht.kategorie,
            "tier": self.atlas_repo.get_tier(pflicht.id),
            "quelle": quelle_clean,
            "pflicht": pflicht_block,
            "verantwortlich": list(pflicht.pflicht.verantwortlich or []),
            "frequenz": pflicht.pflicht.frequenz,
            "sanktion": extras.get("sanktion"),
            "cross_refs": cross_refs_resolved,
            "tags": list(extras.get("tags") or []),
            "inferenz": inferenz_kompakt,
            "recherche_notiz": recherche_notiz,
            "entwurf_disclaimer": entwurf_disclaimer,
            "md_qpr_aspekt": md_qpr_aspekt,
            "aufbewahrung_jahre": aufbewahrung_jahre,
        }

    # ── Tool: get_org_profil ─────────────────────────────────────────────
    def _tool_get_org_profil(self) -> dict[str, Any]:
        profil = build_org_profil_from_db(self.db, self.org_id)
        return profil.as_flat_dict()

    # ── Tool: get_pflicht_relevanz_grund ─────────────────────────────────
    def _tool_get_pflicht_relevanz_grund(self, pflicht_id: str) -> dict[str, Any]:
        """Erklaert WARUM eine Pflicht fuer die Org relevant ist.

        Ablauf:
        1) Pflicht aus Atlas laden — Fehler wenn unbekannt.
        2) AtlasFilter.matches() prueft Geltungsbereich (N1).
           Nicht im Geltungsbereich → relevant=False.
        3) InferenceEngine.evaluate() liefert die erste matchende
           Wenn-Dann-Regel (N2) inkl. Status-Vorschlag + Begruendung.
        4) Antwort enthaelt Geltungsbereich-Spec und Inferenz-Trace.
        """
        pflicht = self.atlas_repo.get(pflicht_id)
        if pflicht is None:
            return {"error": f"Pflicht-ID '{pflicht_id}' nicht im Atlas gefunden"}

        profil = build_org_profil_from_db(self.db, self.org_id)

        # (1) Geltungsbereich-Match (N1)
        filt = AtlasFilter(self.atlas_repo)
        match, unvollstaendig = filt.matches(pflicht, profil)
        if not match:
            return {
                "id": pflicht.id,
                "titel": pflicht.titel,
                "relevant": False,
                "begruendung": "Pflicht greift nicht (Geltungsbereich).",
                "geltungsbereich": pflicht.geltungsbereich.model_dump(),
            }

        gb_spec = pflicht.geltungsbereich.model_dump()
        geltungsbereich_match = {
            "rechtsform": {
                "erwartet": list(gb_spec.get("rechtsform") or []) or "alle",
                "org_wert": profil.rechtsform,
            },
            "groesse": {
                "erwartet": gb_spec.get("groesse") or {},
                "org_beschaeftigte": profil.groesse_min_beschaeftigte,
            },
            "branche": {
                "erwartet": list(gb_spec.get("branche") or []) or "alle",
                "org_wert": list(profil.branche or []),
            },
            "bundesland": {
                "erwartet": gb_spec.get("bundesland") or "alle",
                "org_wert": list(profil.bundesland or []),
            },
            "leistung": {
                "erwartet": list(gb_spec.get("leistung") or []) or "alle",
                "org_wert": list(profil.leistung or []),
            },
            "profil_unvollstaendig": unvollstaendig,
        }

        # (2) Inferenz-Match (N2) — erste matchende Regel gewinnt.
        # Sprint 3: wir verwenden ``evaluate_single(trace=True)``, damit der
        # Chat dieselbe strukturierte Erklaerung liefert wie der Admin-Debug-
        # Drawer (welches wenn-Feld hat wie gematcht, welche Felder fehlen).
        engine = InferenceEngine()
        trace = engine.evaluate_single(pflicht, profil, trace=True)
        assert isinstance(trace, dict)  # trace=True → immer dict
        inferenz_match: dict[str, Any] | None = None
        if trace["matched_rule_index"] is not None and pflicht.inferenz:
            regel = pflicht.inferenz[trace["matched_rule_index"]]
            inferenz_match = {
                "regel_index": trace["matched_rule_index"],
                "wenn": dict(regel.wenn or {}),
                "dann": {
                    "status_vorschlag": trace["status_vorschlag"],
                    "begruendung": trace["begruendung"],
                    "next_steps": list(regel.dann.get("next_steps") or []),
                    "review_in_monaten": regel.dann.get("review_in_monaten"),
                },
                "matched_wenn_fields": trace["matched_wenn_fields"],
                "profil_unvollstaendig_felder": trace["profil_unvollstaendig_felder"],
            }

        return {
            "id": pflicht.id,
            "titel": pflicht.titel,
            "relevant": True,
            "geltungsbereich_match": geltungsbereich_match,
            "inferenz_match": inferenz_match,
            # Sprint 3: vollstaendiges Trace mit ausgewerteten Bedingungen.
            # Auch ohne match (None) verfuegbar, damit das Chat-UI sagen kann
            # "Profil unvollstaendig — diese Felder fehlen".
            "inferenz_trace": trace,
        }

    # ── Tool: get_org_status ─────────────────────────────────────────────
    def _tool_get_org_status(self, pflicht_id: str | None = None) -> dict[str, Any]:
        if pflicht_id:
            s = status_repo.get(self.db, self.org_id, pflicht_id)
            if s is None:
                return {
                    "pflicht_id": pflicht_id,
                    "status": None,
                    "hinweis": "Kein gespeicherter Status — Inferenz noch nicht gelaufen oder Pflicht nicht relevant.",
                }
            return {
                "pflicht_id": pflicht_id,
                "status": s.status,
                "status_quelle": s.status_quelle,
                "naechste_pruefung": (
                    s.naechste_pruefung.isoformat()
                    if s.naechste_pruefung else None
                ),
            }
        # Aggregat
        rows = status_repo.get_by_org(self.db, self.org_id)
        counter: dict[str, int] = {}
        for r in rows:
            counter[r.status] = counter.get(r.status, 0) + 1
        return {"gesamt": len(rows), "verteilung": counter}

    # ── Tool: get_readiness_status ───────────────────────────────────────
    def _tool_get_readiness_status(
        self, question_code: str | None = None,
    ) -> dict[str, Any]:
        """Cross-Link Chat → Readiness (Phase A).

        Ohne ``question_code``: Compliance-Score + Top-5-Gaps des aktuellen
        Assessments. Mit ``question_code``: spezifisches Item + Bewertung.

        Der "Compliance-Score" hier ist der Readiness-Bearbeitungsstand (#K2)
        — bewusst KEINE Qualitaetsnote, sondern Anteil beantworteter Items.
        Das ist eine konsistente Lesart zum Readiness-Wizard.
        """
        from app.repositories import readiness_repository
        from app.services import readiness_service

        # Aktives Assessment finden — wenn keins existiert, sind wir fertig.
        assessment = readiness_repository.get_active_assessment(self.db, self.org_id)
        if assessment is None:
            # Fallback: irgendein bereits completed-Assessment? Sonst nichts.
            completed = readiness_repository.list_completed_assessments(
                self.db, self.org_id,
            )
            if not completed:
                return {
                    "hinweis": (
                        "Es wurde noch kein Readiness-Check angelegt — "
                        "lege im Cockpit unter 'Readiness' einen neuen "
                        "Selbstcheck an."
                    ),
                    "assessment_id": None,
                }
            assessment = completed[0]

        # Detail laden — enthaelt Scores + Items + Ampel.
        detail = readiness_service.build_assessment_detail(
            self.db, self.org_id, assessment.id,
        )
        if detail is None:  # pragma: no cover — defensive
            return {"error": "Assessment konnte nicht geladen werden."}

        scores = detail["scores"]

        # ── Einzelnes Item ─────────────────────────────────────────
        if question_code:
            # Normalisierung: User tippt evtl. "QB5.2.1" oder "5.2.1".
            qc = question_code.strip()
            qc_norm = qc.upper().lstrip("Q").lstrip("B")  # "QB5.2.1" → "5.2.1"
            # Tree erneut laden — wir brauchen Aspekt + Item-Texte.
            from app.repositories import checklist_repository
            tree = checklist_repository.get_tree(self.db, assessment.version_id)
            tree = readiness_service._filter_tree(self.db, self.org_id, tree)
            answers_map = {
                a.item_id: a for a in detail["answers"]
            }
            for aspect in tree:
                for item in aspect._items:
                    ic = (item.item_code or "").upper()
                    if ic in {qc.upper(), f"QB{qc_norm}", qc_norm}:
                        ans = answers_map.get(item.id)
                        return {
                            "assessment_id": assessment.id,
                            "item_code": item.item_code,
                            "qb_key": aspect.qb_key,
                            "aspect_code": aspect.aspect_code,
                            "aspect_title": aspect.aspect_title,
                            "text": item.text,
                            "evidence_hint": item.evidence_hint,
                            "bewertungstyp": getattr(
                                aspect, "bewertungstyp", "ABCD",
                            ) or "ABCD",
                            "status": ans.status if ans else None,
                            "note": ans.note if ans else None,
                            "hinweis": (
                                "Im Readiness-Wizard unter "
                                f"/readiness/{assessment.id}/qb/{aspect.qb_key} "
                                "bewertbar."
                            ),
                        }
            return {
                "error": (
                    f"Item '{question_code}' wurde im aktuellen Readiness-"
                    f"Katalog (Version {assessment.version_id}) nicht "
                    "gefunden."
                ),
            }

        # ── Score-Uebersicht + Top-5-Gaps ──────────────────────────
        gaps = readiness_service.build_gaps(self.db, self.org_id, assessment.id)
        top_gaps: list[dict[str, Any]] = []
        if gaps:
            # Flatten + Severity-Sortierung (D > C > nein > offen > B/teilweise).
            sev_rank = {
                "D": 0, "C": 1, "nein": 2, "offen": 3,
                "B": 4, "teilweise": 5,
            }
            flat: list[dict[str, Any]] = []
            for qb_key, items in (gaps.get("gaps_by_qb") or {}).items():
                for it in items:
                    flat.append({
                        "qb_key": qb_key,
                        "item_code": it.get("item_code"),
                        "aspect_title": it.get("aspect_title"),
                        "text": it.get("text"),
                        "status": it.get("status"),
                    })
            flat.sort(key=lambda g: sev_rank.get(g.get("status") or "", 99))
            top_gaps = flat[:5]

        qb_ampeln = {
            k: {"ampel": v.get("ampel"), "score": v.get("score")}
            for k, v in (scores.get("qb_scores") or {}).items()
        }
        return {
            "assessment_id": assessment.id,
            "pruefjahr": getattr(assessment, "pruefjahr", None),
            "compliance_score": scores.get("overall_score"),
            "overall_ampel": scores.get("overall_ampel"),
            "overall_ampel_reason": scores.get("overall_ampel_reason"),
            "total_items": scores.get("total_items"),
            "total_answered": scores.get("total_answered"),
            "qb_ampeln": qb_ampeln,
            "top_gaps": top_gaps,
            "total_gaps": (gaps or {}).get("total_gaps", 0),
            "hinweis": (
                "compliance_score = Bearbeitungsstand (Anteil beantworteter "
                "Items), KEINE Qualitaetsnote. Ampel reflektiert den "
                "schwersten Befund je QB."
            ),
        }

    # ── Dispatch ─────────────────────────────────────────────────────────
    def run_tool(self, name: str, raw_input: dict[str, Any]) -> dict[str, Any]:
        """Fuehrt ein vom Modell vorgeschlagenes Tool aus. Whitelist-Dispatch."""
        # org_id wird IMMER aus self.org_id gezogen — wir ignorieren jegliche
        # org_id-Aehnlichen Felder, die das Modell setzen koennte.
        sanitized = {
            k: v for k, v in (raw_input or {}).items()
            if k not in ("org_id", "ctx", "user_id")
        }
        try:
            if name == "get_atlas_pflichten":
                result = self._tool_get_atlas_pflichten(
                    filter=sanitized.get("filter"),
                )
            elif name == "get_pflicht_detail":
                pflicht_id = sanitized.get("pflicht_id")
                if not pflicht_id:
                    result = {"error": "pflicht_id ist required."}
                else:
                    result = self._tool_get_pflicht_detail(str(pflicht_id))
            elif name == "get_pflicht_relevanz_grund":
                pflicht_id = sanitized.get("pflicht_id")
                if not pflicht_id:
                    result = {"error": "pflicht_id ist required."}
                else:
                    result = self._tool_get_pflicht_relevanz_grund(str(pflicht_id))
            elif name == "get_org_profil":
                result = self._tool_get_org_profil()
            elif name == "get_org_status":
                result = self._tool_get_org_status(
                    pflicht_id=sanitized.get("pflicht_id"),
                )
            elif name == "get_readiness_status":
                result = self._tool_get_readiness_status(
                    question_code=sanitized.get("question_code"),
                )
            else:
                result = {"error": f"Unbekanntes Tool: {name}"}
        except Exception as exc:  # pragma: no cover — Sicherheitsnetz
            logger.exception("Chat-Tool %s failed", name)
            result = {"error": f"Tool-Aufruf fehlgeschlagen: {exc!s}"}

        # Kompakte Zusammenfassung fuer die UI-Transparenz
        summary = _summarize_tool_result(name, sanitized, result)
        self._tool_records.append(
            _ToolCallRecord(tool=name, input=sanitized, summary=summary),
        )
        return result

    @property
    def tool_records(self) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self._tool_records]


def _safe_iso(val: Any) -> Any:
    """Defensiver date-Serializer fuer Atlas-Felder.

    Hintergrund: Das Atlas-YAML-Schema erlaubt fuer Datumsfelder zwei Formen
    nebeneinander —
      * echtes ISO-date (Pydantic parst es als ``datetime.date``), oder
      * Freitext-Frist wie ``"binnen 72 Stunden"`` /
        ``"vor erstmaligem Einsatz"`` (Pydantic laesst den String stehen,
        weil ``erste_faelligkeit`` als ``str | None`` typisiert ist).

    Ohne diesen Helper crashed ``val.isoformat()`` auf den Freitext-Werten
    mit ``AttributeError: 'str' object has no attribute 'isoformat'`` —
    in Produktion genau der Chat-Detail-Crash, der mit P-051/Brandschutz-
    Aushang sichtbar wurde.
    """
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, str):
        return val
    # Pydantic-Strings oder andere isoformat-fähige Objekte
    if hasattr(val, "isoformat"):
        try:
            return val.isoformat()
        except Exception:
            return str(val)
    return None


def _summarize_tool_result(
    tool: str, raw_input: dict[str, Any], result: dict[str, Any],
) -> str:
    """Kurz-String fuer die UI-Anzeige 'KI prueft: ...'."""
    args = ", ".join(f"{k}={v!r}" for k, v in raw_input.items())
    if tool == "get_atlas_pflichten":
        return f"get_atlas_pflichten({args}) → {result.get('total', 0)} Pflichten"
    if tool == "get_pflicht_detail":
        if "error" in result:
            return f"get_pflicht_detail({args}) → {result['error']}"
        return f"get_pflicht_detail({args}) → {result.get('titel', '?')}"
    if tool == "get_pflicht_relevanz_grund":
        if "error" in result:
            return f"get_pflicht_relevanz_grund({args}) → {result['error']}"
        if not result.get("relevant"):
            return f"get_pflicht_relevanz_grund({args}) → nicht relevant"
        inf = result.get("inferenz_match") or {}
        dann = inf.get("dann") or {}
        status = dann.get("status_vorschlag") or "ohne-Inferenz"
        return f"get_pflicht_relevanz_grund({args}) → relevant ({status})"
    if tool == "get_org_profil":
        return "get_org_profil() → Profil geladen"
    if tool == "get_org_status":
        if raw_input.get("pflicht_id"):
            return f"get_org_status({args}) → {result.get('status')}"
        return f"get_org_status() → {result.get('gesamt', 0)} Status-Eintraege"
    if tool == "get_readiness_status":
        if "error" in result:
            return f"get_readiness_status({args}) → {result['error']}"
        if raw_input.get("question_code"):
            return (
                f"get_readiness_status({args}) → "
                f"{result.get('item_code') or '?'}: "
                f"{result.get('status') or 'unbeantwortet'}"
            )
        gaps = result.get("total_gaps", 0)
        score = result.get("compliance_score")
        score_pct = f"{round(score * 100)}%" if isinstance(score, (int, float)) else "—"
        return (
            f"get_readiness_status() → Score {score_pct}, "
            f"Ampel {result.get('overall_ampel', '?')}, {gaps} Gaps"
        )
    return f"{tool}({args})"


# ─── Rate-Limit ─────────────────────────────────────────────────────────────


def check_rate_limit(db: Session, org_id: int) -> None:
    """Wirft 429, wenn die Org das Stundenlimit ueberschritten hat."""
    since = datetime.utcnow() - RATE_LIMIT_WINDOW
    count = chat_repository.count_user_messages_since(db, org_id, since)
    if count >= RATE_LIMIT_MAX_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Chat-Limit erreicht ({RATE_LIMIT_MAX_PER_HOUR} Nachrichten/Stunde). "
                "Bitte versuche es in einer Stunde erneut."
            ),
        )


# ─── Anthropic-Wrapper ──────────────────────────────────────────────────────


def _require_anthropic_client():
    """Liefert einen Anthropic-Client — 503 wenn nicht konfiguriert."""
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Chat ist derzeit nicht verfuegbar (kein API-Key konfiguriert).",
        )
    try:
        import anthropic
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Paket nicht installiert (anthropic fehlt).",
        ) from exc
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def _require_async_anthropic_client():
    """Liefert einen Async-Anthropic-Client fuer Streaming — 503 wenn nicht konfiguriert.

    Streaming braucht den async-Client, weil ``messages.stream(...)`` nur
    auf ``AsyncAnthropic`` einen async-Iterator liefert. Der sync-Client
    blockiert sonst den Event-Loop, was die SSE-Antwort an andere Clients
    stalled (FastAPI laeuft single-threaded pro Worker).
    """
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Chat ist derzeit nicht verfuegbar (kein API-Key konfiguriert).",
        )
    try:
        import anthropic
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Paket nicht installiert (anthropic fehlt).",
        ) from exc
    return anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)


def run_chat_turn(
    *,
    db: Session,
    org_id: int,
    atlas_repo: Any,
    history: list[dict[str, Any]],
    user_message: str,
    client: Any | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Fuehrt einen kompletten Tool-Use-Loop fuer EINE User-Frage aus.

    Parameters
    ----------
    history:
        Bisheriger Anthropic-Message-Verlauf ohne die aktuelle User-Frage.
        Format: ``[{"role": "user"|"assistant", "content": str}, …]``.
    user_message:
        Aktuelle User-Frage (Plain-Text, bereits sanitisiert/getrimmt).
    client:
        Optionaler bereits gebauter Anthropic-Client (fuer Tests/Mocks).

    Returns
    -------
    (assistant_text, tool_records):
        Finale Assistant-Antwort als Plain-Text und die Liste der
        Tool-Calls (fuer Persistenz + UI-Transparenz).
    """
    client = client or _require_anthropic_client()
    service = ChatService(db=db, org_id=org_id, atlas_repo=atlas_repo)

    messages: list[dict[str, Any]] = list(history)
    # History-Truncation: bei sehr langen Conversations nur den juengsten
    # Schwanz behalten, damit Token-Budget + Latenz pro Turn nicht
    # quadratisch wachsen. Wir kappen VOR dem Append der aktuellen Frage,
    # damit die neue User-Message garantiert dabei ist.
    if len(messages) > _MAX_HISTORY_MESSAGES:
        messages = messages[-_MAX_HISTORY_MESSAGES:]
    messages.append({"role": "user", "content": user_message})

    tools = _tool_specs()
    assistant_text = ""

    for _round in range(_MAX_TOOL_ROUNDS):
        resp = client.messages.create(
            model=settings.ki_model,
            max_tokens=min(settings.ki_max_tokens, 2000),
            system=[
                {
                    "type": "text",
                    "text": _SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=tools,
            messages=messages,
        )

        # Tool-Use erkennen
        tool_uses: list[Any] = [
            b for b in resp.content if getattr(b, "type", None) == "tool_use"
        ]
        text_blocks = [
            b for b in resp.content if getattr(b, "type", None) == "text"
        ]
        assistant_text = "".join(getattr(b, "text", "") for b in text_blocks)

        # stop_reason == "tool_use" → Tools ausfuehren und weitermachen
        if getattr(resp, "stop_reason", None) == "tool_use" and tool_uses:
            # Assistant-Antwort (mit Tool-Use-Bloecken) ans History anhaengen.
            # Anthropic erwartet die Bloecke 1:1 zurueck — wir geben das
            # vollstaendige content-Array (Text + tool_use) weiter.
            messages.append({
                "role": "assistant",
                "content": [_block_to_dict(b) for b in resp.content],
            })

            # Tools ausfuehren und tool_result-Bloecke bauen
            tool_results: list[dict[str, Any]] = []
            for tu in tool_uses:
                result = service.run_tool(
                    tu.name, dict(getattr(tu, "input", {}) or {}),
                )
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": _stringify_result(result),
                })
            messages.append({"role": "user", "content": tool_results})
            continue

        # end_turn (oder max_tokens) → wir sind fertig
        break
    else:
        # Loop-Cap erreicht — wir nehmen die letzte Modell-Antwort, fuegen Hinweis an.
        assistant_text = (
            (assistant_text or "")
            + "\n\n(Hinweis: maximale Tool-Auswertungen erreicht.)"
        ).strip()

    return assistant_text.strip(), service.tool_records


def _block_to_dict(block: Any) -> dict[str, Any]:
    """Anthropic-Response-Block → JSON-serialisierbares Dict."""
    btype = getattr(block, "type", None)
    if btype == "text":
        return {"type": "text", "text": getattr(block, "text", "")}
    if btype == "tool_use":
        return {
            "type": "tool_use",
            "id": getattr(block, "id", ""),
            "name": getattr(block, "name", ""),
            "input": dict(getattr(block, "input", {}) or {}),
        }
    return {"type": btype or "unknown"}


def _stringify_result(result: dict[str, Any]) -> str:
    """JSON-String fuer tool_result — Anthropic akzeptiert auch Listen,
    aber String ist robust und reicht uns fuer alle Faelle."""
    import json
    return json.dumps(result, ensure_ascii=False, default=str)


# ─── Helpers ────────────────────────────────────────────────────────────────


def derive_title(first_message: str) -> str:
    """Kurzer Titel aus der ersten User-Message (erste 60 Zeichen, ein Wort gerundet)."""
    msg = (first_message or "").strip().replace("\n", " ")
    if len(msg) <= 60:
        return msg or "Neue Frage"
    cut = msg[:60].rsplit(" ", 1)[0]
    return (cut + "…") if cut else (msg[:60] + "…")


# ─── SSE-Streaming ──────────────────────────────────────────────────────────


async def stream_chat_turn(
    *,
    db: Session,
    org_id: int,
    user_id: int | None,
    atlas_repo: Any,
    user_message: str,
    conversation_id: int | None = None,
    client: Any | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Async-Generator: liefert SSE-Events fuer einen kompletten Chat-Turn.

    Yields Event-Dicts mit ``type`` und passendem Payload:
    * ``conversation_started`` — ``{conversation_id, user_message_id}``
    * ``tool_call_started``    — ``{tool_name, tool_input, call_id}``
    * ``tool_call_finished``   — ``{call_id, result_summary}``
    * ``text_delta``           — ``{delta}``
    * ``done``                 — ``{assistant_message_id, total_text, tool_calls}``
    * ``error``                — ``{detail}``

    Persistenz:
        * User-Message wird SOFORT (vor Anthropic) committed (wie POST /message).
        * Bei CancelledError (Client-Disconnect) wird die bisher gesammelte
          Assistant-Antwort partiell persistiert — UI kann beim Neuladen den
          abgebrochenen Turn sehen ("...(Stream abgebrochen)").

    Tenant-Isolation: ``org_id`` wird in ChatService verdrahtet — Modell
    kann kein anderes Tenant adressieren.
    """
    from app.repositories import chat_repository
    from app.services.html_sanitizer import sanitize_template_html
    import re as _re

    # ── User-Message sanitisieren (HTML strippen) ──────────────────
    cleaned = sanitize_template_html(user_message or "")
    user_text = _re.sub(r"<[^>]+>", "", cleaned).strip()
    if not user_text:
        yield {"type": "error", "detail": "Leere Nachricht nach Sanitisierung."}
        return

    # ── Rate-Limit (DB-basiert, identisch zu sync-Endpoint) ────────
    try:
        check_rate_limit(db, org_id)
    except HTTPException as exc:
        yield {"type": "error", "detail": str(exc.detail)}
        return

    # ── Conversation laden oder anlegen ────────────────────────────
    if conversation_id is None:
        conv = chat_repository.create_conversation(
            db,
            org_id=org_id,
            user_id=user_id,
            titel=derive_title(user_text),
        )
        history: list[dict[str, Any]] = []
    else:
        conv = chat_repository.get_conversation(db, conversation_id, org_id)
        if conv is None:
            yield {"type": "error", "detail": "Conversation nicht gefunden"}
            return
        history = [
            {"role": m.role, "content": m.content}
            for m in chat_repository.list_messages(db, conv.id, org_id)
        ]

    # ── User-Message persistieren BEVOR der Stream startet ─────────
    user_msg = chat_repository.add_message(
        db, conversation=conv, role="user", content=user_text,
    )
    db.commit()
    db.refresh(user_msg)
    db.refresh(conv)
    conv_id = conv.id
    user_msg_id = user_msg.id

    yield {
        "type": "conversation_started",
        "conversation_id": conv_id,
        "user_message_id": user_msg_id,
    }

    # ── Anthropic-Client + Service ─────────────────────────────────
    try:
        anthropic_client = client or _require_async_anthropic_client()
    except HTTPException as exc:
        yield {"type": "error", "detail": str(exc.detail)}
        return

    service = ChatService(db=db, org_id=org_id, atlas_repo=atlas_repo)

    messages: list[dict[str, Any]] = list(history)
    if len(messages) > _MAX_HISTORY_MESSAGES:
        messages = messages[-_MAX_HISTORY_MESSAGES:]
    messages.append({"role": "user", "content": user_text})

    tools = _tool_specs()
    total_text = ""
    idle_timeout = float(settings.chat_stream_idle_timeout_seconds or 60)

    async def _persist_partial() -> int | None:
        """Speichert die bisher gesammelte Assistant-Antwort.

        Aufruf bei CancelledError oder Error im Stream — UI sieht den
        partiellen Turn beim Neuladen ('...(abgebrochen)').
        """
        if not total_text and not service.tool_records:
            return None
        msg = chat_repository.add_message(
            db,
            conversation=conv,
            role="assistant",
            content=(total_text + "\n\n(Stream abgebrochen)").strip(),
            tool_calls=service.tool_records,
        )
        db.commit()
        return msg.id

    try:
        for _round in range(_MAX_TOOL_ROUNDS):
            round_tool_uses: list[dict[str, Any]] = []
            round_text_blocks: list[str] = []
            round_content_blocks: list[dict[str, Any]] = []
            stop_reason: str | None = None
            # Pro Tool-Call sammeln wir input_json_delta-Fragmente, damit der
            # finale .input zusammengebaut werden kann.
            tool_input_buffers: dict[int, dict[str, Any]] = {}

            async def _consume_stream():
                """Konsumiert Anthropic-Stream-Events fuer EINE Round."""
                nonlocal stop_reason
                async with anthropic_client.messages.stream(
                    model=settings.ki_model,
                    max_tokens=min(settings.ki_max_tokens, 2000),
                    system=[
                        {
                            "type": "text",
                            "text": _SYSTEM_PROMPT,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                    tools=tools,
                    messages=messages,
                ) as stream:
                    async for event in stream:
                        yield event
                    # Nach Stream-Ende: finale Message holen
                    final_msg = await stream.get_final_message()
                    yield {"__final__": final_msg}

            try:
                async for event in _idle_timeout_iter(_consume_stream(), idle_timeout):
                    # Final-Message-Sentinel
                    if isinstance(event, dict) and "__final__" in event:
                        fm = event["__final__"]
                        stop_reason = getattr(fm, "stop_reason", None)
                        # Komplette content-Bloecke fuer Re-Injection im naechsten Round
                        for b in getattr(fm, "content", []) or []:
                            round_content_blocks.append(_block_to_dict(b))
                        continue

                    etype = getattr(event, "type", None)

                    if etype == "content_block_start":
                        block = getattr(event, "content_block", None)
                        btype = getattr(block, "type", None)
                        idx = getattr(event, "index", 0)
                        if btype == "tool_use":
                            tool_input_buffers[idx] = {
                                "id": getattr(block, "id", ""),
                                "name": getattr(block, "name", ""),
                                "json": "",
                            }
                            yield {
                                "type": "tool_call_started",
                                "tool_name": getattr(block, "name", ""),
                                "tool_input": {},
                                "call_id": getattr(block, "id", ""),
                            }

                    elif etype == "content_block_delta":
                        delta = getattr(event, "delta", None)
                        dtype = getattr(delta, "type", None)
                        if dtype == "text_delta":
                            text = getattr(delta, "text", "") or ""
                            if text:
                                total_text += text
                                round_text_blocks.append(text)
                                yield {"type": "text_delta", "delta": text}
                        elif dtype == "input_json_delta":
                            idx = getattr(event, "index", 0)
                            partial = getattr(delta, "partial_json", "") or ""
                            buf = tool_input_buffers.get(idx)
                            if buf is not None:
                                buf["json"] += partial

                    elif etype == "message_delta":
                        delta = getattr(event, "delta", None)
                        sr = getattr(delta, "stop_reason", None)
                        if sr:
                            stop_reason = sr

                    elif etype == "message_stop":
                        # Letztes Event vor get_final_message
                        pass
            except asyncio.TimeoutError:
                yield {
                    "type": "error",
                    "detail": (
                        f"Anthropic-Stream Idle-Timeout nach "
                        f"{idle_timeout:.0f}s."
                    ),
                }
                await _persist_partial()
                return

            # Tool-Use-Bloecke aus den Buffers materialisieren
            for idx, buf in tool_input_buffers.items():
                try:
                    parsed_input = json.loads(buf["json"]) if buf["json"] else {}
                except json.JSONDecodeError:
                    parsed_input = {}
                round_tool_uses.append({
                    "id": buf["id"],
                    "name": buf["name"],
                    "input": parsed_input,
                })

            # stop_reason == tool_use → Tools ausfuehren + nochmal in den Loop
            if stop_reason == "tool_use" and round_tool_uses:
                # Assistant-Message (mit Tool-Use-Bloecken) ans History anhaengen
                messages.append({
                    "role": "assistant",
                    "content": round_content_blocks,
                })

                tool_results: list[dict[str, Any]] = []
                for tu in round_tool_uses:
                    yield {
                        "type": "tool_call_started",
                        "tool_name": tu["name"],
                        "tool_input": tu["input"],
                        "call_id": tu["id"],
                    }
                    result = service.run_tool(tu["name"], dict(tu["input"]))
                    summary = service._tool_records[-1].summary if service._tool_records else ""
                    yield {
                        "type": "tool_call_finished",
                        "call_id": tu["id"],
                        "result_summary": summary,
                    }
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tu["id"],
                        "content": _stringify_result(result),
                    })
                messages.append({"role": "user", "content": tool_results})
                continue

            break
        else:
            # Loop-Cap erreicht
            note = "\n\n(Hinweis: maximale Tool-Auswertungen erreicht.)"
            total_text = (total_text + note).strip()
            yield {"type": "text_delta", "delta": note}

        # ── Assistant-Message final persistieren ───────────────────
        assistant_msg = chat_repository.add_message(
            db,
            conversation=conv,
            role="assistant",
            content=total_text.strip(),
            tool_calls=service.tool_records,
        )
        db.commit()
        db.refresh(assistant_msg)

        yield {
            "type": "done",
            "assistant_message_id": assistant_msg.id,
            "total_text": total_text.strip(),
            "tool_calls": service.tool_records,
        }

    except (asyncio.CancelledError, GeneratorExit):
        # Client hat disconnected → partielle Antwort sichern (best-effort).
        #
        # FastAPI/Starlette closed bei Client-Disconnect den StreamingResponse-
        # Generator via ``aclose()`` — Python wirft dabei ``GeneratorExit`` an
        # die aktuell aktive yield-Stelle. uvicorn cancelled zusaetzlich die
        # umgebende Task → ``CancelledError``. Beide muessen das Partial-Persist
        # triggern, damit die User-Frage und der bis-dahin gestreamte Text
        # nicht verloren gehen (UI zeigt "...(Stream abgebrochen)").
        try:
            await _persist_partial()
        except Exception:  # pragma: no cover — Cleanup-Fehler darf nicht maskieren
            logger.exception("Partial-persist nach Cancel/GeneratorExit fehlgeschlagen")
        raise
    except Exception as exc:  # pragma: no cover — Sicherheitsnetz
        logger.exception("stream_chat_turn fehlgeschlagen")
        try:
            await _persist_partial()
        except Exception:
            logger.exception("Partial-persist nach Error fehlgeschlagen")
        yield {"type": "error", "detail": f"Stream-Fehler: {exc!s}"}


async def _idle_timeout_iter(
    aiter: AsyncIterator[Any], timeout_seconds: float,
) -> AsyncIterator[Any]:
    """Wrappt einen async-Iterator und wirft TimeoutError, wenn zwischen zwei
    Events laenger als ``timeout_seconds`` nichts kommt.

    Wir koennen nicht ``asyncio.wait_for(__anext__())`` direkt nutzen, weil
    bei Timeout der underlying Stream sauber geschlossen werden muss — das
    macht ``__anext__`` cancellation-safe ueber den shielded helper.
    """
    while True:
        try:
            item = await asyncio.wait_for(aiter.__anext__(), timeout=timeout_seconds)
        except StopAsyncIteration:
            return
        yield item
