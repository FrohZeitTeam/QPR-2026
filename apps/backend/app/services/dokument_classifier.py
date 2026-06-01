"""Dokument-Klassifikator — Atlas-Pflicht via Claude-Haiku (Issue #252).

Nimmt einen Dateinamen + Text-Auszug entgegen und liefert die wahrscheinlichste
Atlas-Pflicht zurueck. Verwendet Anthropic Claude (Haiku — schnell + guenstig)
mit erzwungener Tool-Use, damit garantiert ein JSON-Dict mit
``pflicht_id``, ``confidence``, ``reasoning`` zurueckkommt — kein freier Text,
keine Halluzination eines Markdown-Snippets.

Konfiguration
-------------
* ``ANTHROPIC_API_KEY`` muss gesetzt sein, sonst raises ``ClassifierUnavailable``
  (API-Layer mappt auf HTTP 503).
* Modell ist hart auf ``claude-haiku-4-5`` gepinnt — wir wollen pro Batch
  hunderte Klassifikationen ohne den teuren Opus-Tarif.

Atlas-Kontext
-------------
Der Aufrufer uebergibt eine kompakte Liste aller Atlas-Pflichten (id, titel,
optional kategorie). Wir bauen daraus den System-Prompt. Bei sehr grossen
Atlas-Snapshots (>200 Pflichten) kuerzen wir auf eine ID-+-Titel-Liste — der
Reasoning-Branch bekommt also nie den vollen YAML-Inhalt.

Halluzinations-Schutz
---------------------
Nach dem Claude-Call wird die zurueckgelieferte ``pflicht_id`` gegen die
uebergebene Atlas-Liste validiert — kommt eine erfundene ID, geben wir
``pflicht_id=None`` zurueck und packen einen Hinweistext in ``reasoning``.
So kann das Frontend den QMB klar darauf hinweisen, dass die Zuordnung
*manuell* erfolgen muss.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable

from app.core.settings import settings


logger = logging.getLogger(__name__)


# Hartes Pin auf das schnellste Claude-Modell. Klassifikation ist eine
# Massen-Operation — Opus waere hier unverhaeltnismaessig teuer.
_CLASSIFIER_MODEL = "claude-haiku-4-5"

# Maximaler Text-Auszug, der an die KI gesendet wird. Lange QM-Handbuecher
# muessen NICHT vollstaendig analysiert werden — die ersten 4 KB Text reichen
# in der Praxis fuer eine zuverlaessige Klassifikation, halten Token-Kosten
# konstant und verhindern Prompt-Injection ueber riesige PDFs.
_MAX_EXCERPT_CHARS = 4000

# Sicherheitsgrenze, wie viele Atlas-Pflichten wir maximal in den System-
# Prompt packen. Realistisch hat unser Atlas ~150 Eintraege; wir cappen
# bei 300, damit ein Atlas-Wachstum nicht stillschweigend in einen
# Token-Overflow rutscht.
_MAX_ATLAS_ENTRIES = 300


class ClassifierUnavailable(RuntimeError):
    """Wird geworfen, wenn ``ANTHROPIC_API_KEY`` fehlt — API-Layer → 503."""


class ClassifierError(RuntimeError):
    """Wird geworfen, wenn die KI-API einen Fehler liefert (Netz/5xx/Format)."""


@dataclass
class ClassificationResult:
    """Ergebnis einer Klassifikation.

    Attributes
    ----------
    pflicht_id:
        Die vorgeschlagene Atlas-Pflicht-ID, oder ``None`` wenn die KI keine
        Zuordnung treffen konnte oder eine erfundene ID zurueckkam.
    confidence:
        Wert in ``[0, 1]``. Bei ``pflicht_id=None`` immer 0.
    reasoning:
        Kurze deutsche Begruendung, die der QMB im UI sieht.
    """

    pflicht_id: str | None
    confidence: float
    reasoning: str


def is_enabled() -> bool:
    """True, wenn ein Anthropic-API-Key konfiguriert ist."""
    return bool(settings.anthropic_api_key)


def _truncate_excerpt(text: str) -> str:
    """Schneidet den Datei-Text-Auszug auf ``_MAX_EXCERPT_CHARS`` zurueck.

    Wir trimmen Whitespace zuerst — leere Zeilen sind als KI-Input wertlos
    und blaeen nur Tokens auf.
    """
    cleaned = "\n".join(
        line.strip() for line in (text or "").splitlines() if line.strip()
    )
    if len(cleaned) <= _MAX_EXCERPT_CHARS:
        return cleaned
    return cleaned[:_MAX_EXCERPT_CHARS]


def _build_atlas_prompt(atlas_pflichten: Iterable[dict]) -> tuple[str, set[str]]:
    """Baut den System-Prompt-Anteil mit dem Atlas-Inventar.

    Returns
    -------
    tuple
        ``(prompt_text, valid_ids)`` — ``valid_ids`` wird spaeter benutzt,
        um halluzinierte IDs zu erkennen.
    """
    valid_ids: set[str] = set()
    lines: list[str] = []
    for idx, entry in enumerate(atlas_pflichten):
        if idx >= _MAX_ATLAS_ENTRIES:
            break
        pid = str(entry.get("id") or "").strip()
        if not pid:
            continue
        titel = str(entry.get("titel") or entry.get("title") or "").strip()
        kategorie = str(entry.get("kategorie") or "").strip()
        valid_ids.add(pid)
        if kategorie:
            lines.append(f"- {pid} [{kategorie}]: {titel}")
        else:
            lines.append(f"- {pid}: {titel}")
    return "\n".join(lines), valid_ids


def classify(
    file_content_excerpt: str,
    dateiname: str,
    atlas_pflichten: list[dict],
) -> ClassificationResult:
    """Klassifiziert ein Dokument gegen die uebergebene Atlas-Pflicht-Liste.

    Parameters
    ----------
    file_content_excerpt:
        Roh-Text-Auszug aus dem Dokument (z. B. erste Seite des PDF). Wird
        intern auf ``_MAX_EXCERPT_CHARS`` zurueckgeschnitten.
    dateiname:
        Original-Dateiname (wichtiger Hinweis fuer die KI — viele QM-Dokumente
        sind im Dateinamen schon klar benannt, etwa ``hygieneplan_2026.docx``).
    atlas_pflichten:
        Liste von Dicts mit mind. ``id`` und ``titel``. ``kategorie`` ist
        optional und wird der KI als Filter-Hinweis mitgegeben.

    Returns
    -------
    ClassificationResult
        Bei fehlendem API-Key wird ``ClassifierUnavailable`` geworfen.
        Bei Netz-/Format-Fehlern wird ``ClassifierError`` geworfen.
        Bei halluzinierter ID (nicht in ``atlas_pflichten``) wird ein Result
        mit ``pflicht_id=None`` und passendem ``reasoning`` zurueckgegeben.
    """
    if not is_enabled():
        raise ClassifierUnavailable(
            "Dokument-Klassifikator nicht konfiguriert "
            "(ANTHROPIC_API_KEY fehlt)."
        )

    try:
        import anthropic  # noqa: PLC0415
    except ImportError as exc:
        raise ClassifierUnavailable(
            "KI-Paket nicht installiert (anthropic fehlt in requirements.txt)"
        ) from exc

    atlas_lines, valid_ids = _build_atlas_prompt(atlas_pflichten)
    if not valid_ids:
        # Ohne Atlas-Inventar haette die KI keine Auswahl — wir reagieren
        # mit einem expliziten Reasoning, damit das Frontend den QMB
        # informieren kann.
        return ClassificationResult(
            pflicht_id=None,
            confidence=0.0,
            reasoning=(
                "Kein Atlas-Inventar geladen — automatische Zuordnung "
                "nicht moeglich."
            ),
        )

    excerpt = _truncate_excerpt(file_content_excerpt)

    system_prompt = (
        "Du bist QM-Experte fuer ambulante Pflegedienste (SGB XI / SGB V). "
        "Deine Aufgabe: Ordne ein hochgeladenes QM-Dokument der "
        "wahrscheinlichsten Atlas-Pflicht zu. "
        "Antworte AUSSCHLIESSLICH ueber das bereitgestellte Tool. "
        "Verwende NUR Pflicht-IDs aus der unten stehenden Liste — "
        "erfinde KEINE neuen IDs. "
        "Confidence muss ein Wert zwischen 0.0 und 1.0 sein "
        "(0.9+ = sehr sicher; <0.5 = unsicher). "
        "Reasoning ist EINE kurze deutsche Begruendung (max. 2 Saetze).\n\n"
        f"Atlas-Inventar ({len(valid_ids)} Pflichten):\n{atlas_lines}"
    )

    user_prompt = (
        f"Dateiname: {dateiname}\n\n"
        "Text-Auszug (Anfang des Dokuments):\n"
        f"---\n{excerpt or '(leerer Auszug)'}\n---\n\n"
        "Welche Atlas-Pflicht passt? Antworte ueber das Tool."
    )

    tool_schema = {
        "type": "object",
        "properties": {
            "pflicht_id": {
                "type": "string",
                "description": (
                    "ID einer Atlas-Pflicht aus der Liste, "
                    "oder leerer String wenn keine passt."
                ),
            },
            "confidence": {
                "type": "number",
                "minimum": 0.0,
                "maximum": 1.0,
                "description": "Sicherheit der Zuordnung.",
            },
            "reasoning": {
                "type": "string",
                "description": "Kurze deutsche Begruendung (max. 2 Saetze).",
            },
        },
        "required": ["pflicht_id", "confidence", "reasoning"],
    }
    tool = {
        "name": "klassifiziere_dokument",
        "description": "Liefert die wahrscheinlichste Atlas-Pflicht.",
        "input_schema": tool_schema,
    }

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        resp = client.messages.create(
            model=_CLASSIFIER_MODEL,
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_prompt}],
            tools=[tool],
            tool_choice={"type": "tool", "name": tool.get("name")},
        )
    except anthropic.APIError as exc:
        raise ClassifierError(
            f"Klassifikations-API-Fehler: {exc}"
        ) from exc

    payload: dict | None = None
    for block in resp.content:
        if getattr(block, "type", None) == "tool_use":
            payload = dict(block.input or {})
            break
    if payload is None:
        raise ClassifierError(
            "Klassifikator lieferte keine strukturierte Tool-Antwort."
        )

    pid_raw = str(payload.get("pflicht_id") or "").strip()
    try:
        confidence = float(payload.get("confidence") or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))
    reasoning = str(payload.get("reasoning") or "").strip()

    # Halluzinations-Guard: erfundene IDs werden auf None gemappt.
    if pid_raw and pid_raw not in valid_ids:
        logger.warning(
            "Klassifikator lieferte unbekannte Pflicht-ID %r — verworfen.",
            pid_raw,
        )
        return ClassificationResult(
            pflicht_id=None,
            confidence=0.0,
            reasoning=(
                f"KI schlug unbekannte Pflicht '{pid_raw}' vor — bitte "
                "manuell zuordnen. " + (reasoning or "")
            ).strip(),
        )

    if not pid_raw:
        return ClassificationResult(
            pflicht_id=None,
            confidence=0.0,
            reasoning=reasoning or "Keine eindeutige Zuordnung moeglich.",
        )

    return ClassificationResult(
        pflicht_id=pid_raw,
        confidence=confidence,
        reasoning=reasoning or "—",
    )
