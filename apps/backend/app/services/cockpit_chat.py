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

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.atlas import AtlasFilter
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
    "rate nicht und erfinde keine Pflicht-IDs."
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
        pflicht_block = {
            "art": (
                pflicht.pflicht.art.value
                if hasattr(pflicht.pflicht.art, "value")
                else str(pflicht.pflicht.art)
            ),
            "beschreibung": pflicht.pflicht.beschreibung,
            "verantwortlich": list(pflicht.pflicht.verantwortlich or []),
            "frequenz": pflicht.pflicht.frequenz,
            "erste_faelligkeit": (
                pflicht.pflicht.erste_faelligkeit.isoformat()
                if pflicht.pflicht.erste_faelligkeit else None
            ),
        }

        # Quelle als Dict serialisieren (date → ISO).
        quelle_clean = {
            k: (v.isoformat() if hasattr(v, "isoformat") else v)
            for k, v in quelle.items()
        }

        return {
            "id": pflicht.id,
            "titel": pflicht.titel,
            "kategorie": pflicht.kategorie,
            "tier": self.atlas_repo.get_tier(pflicht.id),
            "quelle": quelle_clean,
            "pflicht": pflicht_block,
            "sanktion": extras.get("sanktion"),
            "cross_refs": list(pflicht.cross_refs or []),
            "tags": list(extras.get("tags") or []),
        }

    # ── Tool: get_org_profil ─────────────────────────────────────────────
    def _tool_get_org_profil(self) -> dict[str, Any]:
        profil = build_org_profil_from_db(self.db, self.org_id)
        return profil.as_flat_dict()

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
            elif name == "get_org_profil":
                result = self._tool_get_org_profil()
            elif name == "get_org_status":
                result = self._tool_get_org_status(
                    pflicht_id=sanitized.get("pflicht_id"),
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
    if tool == "get_org_profil":
        return "get_org_profil() → Profil geladen"
    if tool == "get_org_status":
        if raw_input.get("pflicht_id"):
            return f"get_org_status({args}) → {result.get('status')}"
        return f"get_org_status() → {result.get('gesamt', 0)} Status-Eintraege"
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
        import anthropic  # noqa: PLC0415
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Paket nicht installiert (anthropic fehlt).",
        ) from exc
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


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
