"""KI-Service (Phase 2): Claude-gestützte Textgenerierung für HYBRID- und KI-Dokumente.

Das anthropic-Package wird LAZY importiert (erst beim ersten echten Aufruf),
damit das Fehlen des Pakets oder eines API-Keys den App-Start nicht bricht.

Sicherheitshinweis: Das Modell gibt NUR reinen Fließtext zurück (kein HTML, kein
Markdown). Die Hilfsfunktion to_paragraphs_html() wandelt diesen Text in HTML-
escaped <p>-Blöcke um, bevor er in Jinja2-Vorlagen eingefügt wird. Dort erfolgt
die Einbindung über |safe — Jinja2-Autoescape bleibt ansonsten aktiv.
"""

from __future__ import annotations

import html as _html

from fastapi import HTTPException, status

from app.core.settings import settings

# Stabiler System-Prompt mit cache_control: Der Inhalt ändert sich selten
# → wird von Claude-Prompt-Caching als wiederverwendbares Prefix erkannt.
_DEFAULT_SYSTEM_PROMPT = (
    "Du bist Fachautor:in für Qualitätsmanagement in der ambulanten Pflege "
    "und Betreuung (SGB XI / SGB V). Deine Texte werden für QPR-2026-konforme "
    "Qualitätsmanagement-Dokumente ambulanter Pflegedienste verwendet. "
    "Schreibe sachlich und praezise auf Deutsch, verwende die Hoeflichkeitsform 'Sie', "
    "formuliere prüfungstauglich im Sinne des Medizinischen Dienstes (MD). "
    "Gib NUR Fließtext in Absätzen zurück (ein Leerzeile zwischen Absätzen = neuer Absatz). "
    "KEIN Markdown, KEIN HTML, keine Überschriften, keine Aufzählungszeichen, "
    "keine Nummerierungen — nur reinen Text."
)


def is_enabled() -> bool:
    """True, wenn ein Anthropic-API-Key konfiguriert ist."""
    return bool(settings.anthropic_api_key)


def to_paragraphs_html(text: str) -> str:
    """Wandelt reinen Fließtext (Absätze durch Leerzeile getrennt) in
    HTML-escaped <p>-Blöcke um.

    Jeder Absatz wird einzeln HTML-escaped, dann in <p>…</p> gewrappt.
    So kann kein ungeprüftes HTML aus der KI-Ausgabe in die Vorlage gelangen,
    auch wenn das Modell trotz Anweisung Sonderzeichen enthält.
    """
    if not text or not text.strip():
        return "<p></p>"
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    return "\n".join(f"<p>{_html.escape(p)}</p>" for p in paragraphs)


def generate_section(*, system_prompt: str | None = None, user_prompt: str) -> str:
    """Ruft Claude auf und gibt reinen Fließtext zurück.

    Parameters
    ----------
    system_prompt:
        Optionaler abweichender System-Prompt (Standard: _DEFAULT_SYSTEM_PROMPT).
        Der Prompt erhält cache_control für Prompt-Caching.
    user_prompt:
        Variability-Teil: Organisations-Kontext + Abschnitts-Anforderung.

    Returns
    -------
    str
        Reiner Fließtext, Absätze durch Leerzeile getrennt.

    Raises
    ------
    HTTPException 503
        Wenn kein API-Key konfiguriert ist.
    HTTPException 502/503
        Bei SDK-/API-Fehlern.
    """
    if not is_enabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-gestützte Inhalte sind derzeit nicht verfügbar.",
        )

    # Lazy import: anthropic erst hier laden
    try:
        import anthropic  # noqa: PLC0415
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KI-Paket nicht installiert (anthropic fehlt in requirements.txt)",
        ) from exc

    effective_system = system_prompt or _DEFAULT_SYSTEM_PROMPT

    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        resp = client.messages.create(
            model=settings.ki_model,
            max_tokens=settings.ki_max_tokens,
            system=[
                {
                    "type": "text",
                    "text": effective_system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return text.strip()
    except anthropic.APIError as exc:
        # SDK-Fehler mit HTTP-Status → passender Fehler nach außen
        http_code = getattr(exc, "status_code", None)
        if http_code and http_code >= 500:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"KI-API temporär nicht erreichbar: {exc}",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"KI-API-Fehler: {exc}",
        ) from exc
