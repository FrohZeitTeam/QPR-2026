"""Atlas-Glossar — Tooltips fuer Fachbegriffe via Atlas-Daten (Issue #69).

Speist sich aus dem geladenen AtlasRepository: extrahiert die wichtigsten
Pflicht-Terminologie-Begriffe aus

  - Pflicht-Titeln (z.B. "MDK-Beratung", "Hygieneplan")
  - quelle.gesetz / quelle.paragraph (KRINKO, SGB XI, MPDG, ...)
  - recherche_notiz und beschreibung (Fachbegriffe als Kontext)
  - cross_refs (Verweise auf verwandte Pflichten)

Die Top-50 Begriffe werden als Glossar (term -> definition) zurueckgegeben.

Quelle bleibt 100% Atlas — kein hartkodiertes Lexikon. Wenn der Atlas die
Begriffe nicht liefert, ist das Glossar leer; das ist Absicht (Single Source
of Truth ist qm-research).
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any


# Eine kleine Liste hochrelevanter Pflicht-Akronyme/Fachbegriffe, die im
# Pflege-/QM-Kontext typischerweise unterstrichen werden sollen. Sie steuert
# NUR die Termin-Erkennung — die Definition wird ausschliesslich aus dem
# Atlas (Pflicht-Titel + recherche_notiz + Quelle) ermittelt.
KNOWN_ACRONYMS: tuple[str, ...] = (
    "KRINKO", "RKI", "MDK", "MD", "MDS",
    "SGB-XI", "SGB XI", "SGB-V", "SGB V",
    "QPR", "QM", "QMB", "PDL", "PflegBG",
    "MPDG", "MPBetreibV", "MPG",
    "GefStoffV", "BioStoffV", "ArbSchG", "ArbStaettV", "ArbZG",
    "DGUV", "BGW", "TRGS", "TRBA",
    "IfSG", "BtMG", "BtmVV",
    "DSGVO", "BDSG", "TTDSG",
    "ChemG", "GUV", "PSA",
    "PpUGV", "PeBeM", "PSG",
    "BEM", "SDB", "FFP2", "FFP3",
    "AVV", "VA", "MA", "PA",
    "HACCP",
)


# Regex, der einzelne grossgeschriebene/akronymische Tokens findet
# (z.B. "MDK", "SGB XI", "§ 113b") plus Capitalized-Words.
_TOKEN_RE = re.compile(
    r"\b("
    r"SGB\s?[IVX]+"           # SGB XI / SGB V
    r"|[A-ZÄÖÜ][a-zäöüß]+(?:[A-ZÄÖÜ][a-zäöüß]+)+"  # CamelCase: Hygieneplan, Pflegedokumentation
    r"|[A-ZÄÖÜ]{2,}[a-zäöüß]*[A-ZÄÖÜ]?[a-zäöüß]*"  # Akronyme: KRINKO, MDK, IfSG
    r")\b"
)


def _strip(text: str | None) -> str:
    if not text:
        return ""
    return str(text).strip()


def _short_definition(pflicht: Any, term: str) -> str:
    """Baut die kurze Definition: bevorzugt aus recherche_notiz (erster Satz,
    falls Term darin auftaucht), sonst aus pflicht.beschreibung (erster Satz),
    sonst aus Quelle (gesetz §)."""
    notiz = _strip(getattr(pflicht, "recherche_notiz", None) or "")
    inhalt = getattr(pflicht, "pflicht", None)
    beschreibung = _strip(getattr(inhalt, "beschreibung", "")) if inhalt else ""
    quelle = getattr(pflicht, "quelle", None)
    gesetz = _strip(getattr(quelle, "gesetz", "")) if quelle else ""
    paragraph = _strip(getattr(quelle, "paragraph", "")) if quelle else ""

    # 1. Suche im Notiz-Text nach dem ersten Satz, der den Term enthaelt.
    for source_text in (notiz, beschreibung):
        if not source_text:
            continue
        # einfache Satzsegmentierung
        for sentence in re.split(r"(?<=[\.\!\?])\s+", source_text):
            if term.lower() in sentence.lower():
                return sentence[:240].strip()

    # 2. Fallback: erster Satz der Beschreibung
    if beschreibung:
        first = re.split(r"(?<=[\.\!\?])\s+", beschreibung)[0]
        return first[:240].strip()

    # 3. Fallback: Gesetz/Paragraph
    if gesetz:
        return f"{gesetz}{(' ' + paragraph) if paragraph else ''}".strip()

    return _strip(getattr(pflicht, "titel", "") or term)


def _candidate_terms_from_pflicht(pflicht: Any) -> set[str]:
    """Sammelt alle moeglichen Term-Kandidaten aus einer einzelnen Pflicht."""
    candidates: set[str] = set()
    titel = _strip(getattr(pflicht, "titel", ""))
    notiz = _strip(getattr(pflicht, "recherche_notiz", "") or "")
    quelle = getattr(pflicht, "quelle", None)
    gesetz = _strip(getattr(quelle, "gesetz", "")) if quelle else ""
    inhalt = getattr(pflicht, "pflicht", None)
    beschreibung = _strip(getattr(inhalt, "beschreibung", "")) if inhalt else ""

    blob = " ".join([titel, gesetz, notiz, beschreibung])

    # Bekannte Akronyme zuerst (gross-/kleinschreibungs-tolerant)
    for ak in KNOWN_ACRONYMS:
        if re.search(rf"\b{re.escape(ak)}\b", blob, flags=re.IGNORECASE):
            candidates.add(ak)

    # Regex-getriebene Kandidaten
    for match in _TOKEN_RE.findall(blob):
        token = match.strip()
        if len(token) < 3:
            continue
        # filtere allzu generische Worte
        if token.lower() in {
            "und", "oder", "der", "die", "das", "den", "dem", "ein",
            "eine", "einen", "fuer", "für", "von", "vom", "auf", "mit",
            "ohne", "diese", "dieses", "dieser",
        }:
            continue
        candidates.add(token)

    return candidates


def extract_terms(atlas_repo: Any, limit: int = 50) -> list[dict[str, Any]]:
    """Extrahiert Top-N Pflicht-Terminologie aus den Atlas-Daten.

    Returns:
        Liste von dicts mit {term, definition, source_pflicht_id}, sortiert
        nach Haeufigkeit absteigend (haeufigste Begriffe zuerst).
    """
    if atlas_repo is None:
        return []

    pflichten: list[Any] = getattr(atlas_repo, "master_pflichten", None) or []
    if not pflichten:
        pflichten = getattr(atlas_repo, "pflichten", None) or []

    # Zaehlt, wie oft ein Term in welchen Pflichten auftaucht.
    term_pflicht_map: dict[str, list[Any]] = {}
    counter: Counter[str] = Counter()

    for pflicht in pflichten:
        terms = _candidate_terms_from_pflicht(pflicht)
        for t in terms:
            # Normalisiere Akronym-Casing (KRINKO bleibt KRINKO,
            # CamelCase-Tokens bleiben unveraendert)
            normalized = t
            for ak in KNOWN_ACRONYMS:
                if t.upper() == ak.upper().replace(" ", ""):
                    normalized = ak
                    break
            counter[normalized] += 1
            term_pflicht_map.setdefault(normalized, []).append(pflicht)

    top = counter.most_common(limit)

    out: list[dict[str, Any]] = []
    for term, _count in top:
        source_pflicht = term_pflicht_map[term][0]
        out.append(
            {
                "term": term,
                "definition": _short_definition(source_pflicht, term),
                "source_pflicht_id": getattr(source_pflicht, "id", None),
            }
        )
    return out


def get_glossar(atlas_repo: Any, limit: int = 50) -> list[dict[str, Any]]:
    """Public-Wrapper — fuer API-Layer."""
    return extract_terms(atlas_repo, limit=limit)
