#!/usr/bin/env python3
"""Atlas-Readiness-Mapping erweitern auf P0-Top-30 (Sprint feat/qpr-mvp).

Setzt das Feld ``readiness_qb_refs`` in den Pflicht-YAMLs auf 1-3 QB-Codes,
damit die InlinePflichtCard und der PflichtDetail-Drawer Cross-Links in den
Readiness-Wizard rendern koennen.

Heuristik (siehe docs/atlas-qpr-mapping.md):
  - 5.1.x = Hygiene/Infektionsschutz (KRINKO/IfSG)
  - 7.3.x = Datenschutz (DSGVO/BDSG)
  - 3.4.x = Arbeitsschutz/Arbeitsumgebung (ArbSchG/DGUV/BetrSichV)
  - 4.x   = Personal/Qualifikation (Pflegefachkraft/PDL/Vorbehaltsaufgaben)
  - 6.x   = Dokumentation/Vertrag (Pflegedoku/Pflegevertrag)
  - 5.5.x/5.6.x = MD-QPR/QM-System/Beschwerde
  - 1.x   = Versorgungsgrundlagen (Versorgungsvertrag/IK/Erreichbarkeit)

Wichtige Konvention (folgt der existierenden Demo aus Sprint 3):
  - Codes OHNE 'QB'-Praefix (Bsp. '5.1.1', nicht 'QB5.1.1') — die UI praefixt
    das Display selbst (`QB ${qb}`), und das Schema-Pattern
    `^(QB)?[0-9]+(\\.[0-9]+){1,3}$` laesst beides zu. Konsistenz mit
    bestehenden 5 Demo-Mappings (ifsg-hygieneplan-§36, asr-a22-..., etc.).

Aufruf:
  python apps/backend/scripts/extend_readiness_mappings.py
  python apps/backend/scripts/extend_readiness_mappings.py --dry-run
  python apps/backend/scripts/extend_readiness_mappings.py --atlas-root <pfad>

Verhalten:
  - Idempotent: Pflichten mit nicht-leerer readiness_qb_refs werden uebersprungen
    (kein Overwrite, damit manuell gepflegte Mappings nicht verloren gehen).
  - --force schreibt auch ueber existierende Werte.

Exit-Codes:
  0  OK (alle Mappings gesetzt oder bereits vorhanden)
  1  Hard-Fehler (YAML kaputt, Pflicht-ID nicht gefunden, etc.)
  2  Bootstrap-Fehler (Dependency fehlt)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("FEHLER: PyYAML nicht installiert (pip install PyYAML).", file=sys.stderr)
    sys.exit(2)


# =============================================================================
# Top-30-P0-Mapping (Workshop scope/workshop-p0-top30.md §2 Tier-A + §3 Tier-B)
#
# Format: pflicht_id -> Liste von QB-Refs (1-3 Codes).
# Begruendung der Codes siehe docs/atlas-qpr-mapping.md (Tabelle Pflicht→QB).
#
# Bei Unsicherheit lieber kein Mapping (besser leer als falsch). Das Skript
# ueberspringt Eintraege mit leerer Liste sauber.
# =============================================================================
TOP30_MAPPING: dict[str, list[str]] = {
    # ── Tier-A (22 Pflichten) ────────────────────────────────────────────────
    # 1. Versorgungsvertrag §72 — Eintrittskarte, Grundlage QM
    "versorgungsvertrag-72-sgbxi": ["1.1.1", "5.5.1"],
    # 2. PDL §71 — Personalqualifikation
    "rolle-pdl-bestellung-§71-sgb-xi": ["4.1.1", "5.5.2"],
    # 3. Stellv. PDL — Personalqualifikation/Vertretungsregel
    "rolle-pdl-stellvertretung": ["4.1.2", "5.5.2"],
    # 4. Tariftreue §72 Abs. 3a — Zulassungsvoraussetzung
    "tariftreue-nachweis-72-sgbxi": ["1.1.2"],
    # 5. IK-Nummer §293 SGB V — Abrechnungsgrundlage
    "ik-nummer-beantragen": ["1.1.3"],
    # 6. Erreichbarkeit 24/7 — Versorgungssicherheit
    "erreichbarkeit-24-7": ["1.2.1"],
    # 7. BGW-Anmeldung — Arbeitsschutz-Grundpflicht
    "bgw-anmeldung-gruendung": ["3.4.1"],
    # 8. Vorbehaltsaufgaben §4 PflBG — Personalqualifikation
    "rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg": ["4.1.3"],
    # 9. Pflegevertrag §120 SGB XI — Vertrag mit Klient
    "pflegevertrag-mit-klienten": ["6.1.1"],
    # 10. Pflegedokumentation §630f BGB — Beweislastumkehr, MD-Hauptprueffeld
    "pflegedokumentation-vollstaendigkeit": ["6.1.2", "6.2.1"],
    # 11. Schweigepflicht §203 StGB — Datenschutz/Strafrecht-Schwelle
    "schweigepflicht-203-stgb": ["7.3.3"],
    # 12. Abrechnungsbetrug §263 StGB — QM-System/Compliance
    "abrechnungsbetrug-strafrecht": ["5.6.1"],
    # 13. Hygieneplan §36 IfSG — bereits gesetzt (Demo Sprint 3)
    "ifsg-hygieneplan-§36": ["5.1.1", "5.1.2"],
    # 14. Masernschutz §20 Abs. 9a IfSG — Personalpraevention
    "ifsg-§20-9a-masern-nachweis-einstellung": ["4.2.1", "5.1.4"],
    # 15. GBU §5 ArbSchG — Arbeitsschutz-Grundpflicht
    "arbschg-gefaehrdungsbeurteilung-§5": ["3.4.1", "3.4.2"],
    # 16. BioStoffV-GBU — Arbeitsschutz/Hygiene-Schnittstelle
    "biostoffv-gefaehrdungsbeurteilung-pflege": ["3.4.3", "5.1.5"],
    # 17. Internes QM-System §113 SGB XI — QM-System-Kern
    "internes-qm-system-113-sgbxi": ["5.6.2"],
    # 18. Expertenstandard Dekubitus §113a — MD-Kernindikator
    "expertenstandard-dekubitusprophylaxe-dnqp": ["6.2.2"],
    # 19. DSB Art. 37 DSGVO — Datenschutz-Rolle
    "rolle-dsb-bestellung-art37-dsgvo": ["7.3.4"],
    # 20. VVT Art. 30 DSGVO — Verarbeitungsverzeichnis
    "dsgvo-vvt-art30": ["7.3.1"],
    # 21. TOMs Art. 32 DSGVO — Technische/organisatorische Massnahmen
    "dsgvo-tom-art32": ["7.3.2"],
    # 22. DGUV V1 Jahresunterweisung — Arbeitsschutz-Schulung
    "dguv-v1-unterweisung-jaehrlich": ["3.4.4", "4.2.2"],
    # ── Tier-B (8 ergaenzende Pflichten, zusammen 30) ────────────────────────
    # 23. ArbMedVV Pflichtvorsorge Pflege — Personalpraevention
    "arbmedvv-pflichtvorsorge-pflege": ["3.4.5", "4.2.3"],
    # 24. BtMVV Aufbewahrung — Arzneimittel-Doku
    "btmvv-aufbewahrung-dokumentation": ["6.3.1"],
    # 25. Arbeitsunfall-Anzeige 3-Tage-Frist — Arbeitsschutz-Reaktion
    "dguv-arbeitsunfall-anzeige-3tage": ["3.4.6"],
    # 26. Ersthelfer-Quote DGUV V1 — Erste Hilfe
    "dguv-v1-ersthelfer-quote": ["3.4.7"],
    # 27. Betriebsaerztliche Betreuung DGUV V2 — Arbeitsmedizin
    "dguv-v2-betriebsaerztliche-betreuung": ["3.4.8", "4.2.4"],
    # 28. Sturzprophylaxe DNQP §113a — MD-Kernindikator
    "expertenstandard-sturzprophylaxe-dnqp": ["6.2.3"],
    # 29. QPR-MDK Pruefung anlasslos — MD-QPR-Kern
    "qpr-mdk-pruefung-anlasslos": ["5.6.3"],
    # 30. Beatmung MPBetreibV Einweisung — Medizinprodukte
    "beatmung-mpbetreibv-einweisung": ["4.3.1", "6.4.1"],
}


def _default_atlas_root() -> Path:
    here = Path(__file__).resolve()
    return here.parent.parent / "atlas"


def _find_yaml_by_id(atlas_pflichten: Path, pflicht_id: str) -> Path | None:
    """Sucht <atlas_pflichten>/<kategorie>/<id>.yaml.

    Da Kategorie nicht bekannt ist, wird ueber alle Unterordner gesucht.
    Schemavorgabe: <id>.yaml + id-Feld im Inhalt = identisch.
    """
    target = f"{pflicht_id}.yaml"
    for path in atlas_pflichten.rglob(target):
        return path
    return None


def _process_file(
    path: Path,
    new_refs: list[str],
    dry_run: bool,
    force: bool,
) -> tuple[str, bool]:
    """Verarbeitet eine YAML-Datei.

    Returns:
        (action, changed) — action ist 'set' | 'skip-existing' | 'noop' | 'error'.
    """
    try:
        raw = path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw)
    except Exception as exc:
        print(f"  FEHLER: {path.name}: {exc}", file=sys.stderr)
        return ("error", False)

    if not isinstance(data, dict):
        print(f"  FEHLER: {path.name}: kein Mapping", file=sys.stderr)
        return ("error", False)

    existing = data.get("readiness_qb_refs")
    if isinstance(existing, list) and existing and not force:
        # Idempotent: schon gesetzt -> nicht ueberschreiben.
        if list(existing) == new_refs:
            return ("noop", False)
        return ("skip-existing", False)

    if not new_refs:
        # Leeres Mapping = absichtlich kein Cross-Link gepflegt.
        return ("noop", False)

    # Reihenfolge im YAML beibehalten: readiness_qb_refs gehoert (laut Schema-
    # Konvention und Demo-Beispielen) zwischen 'tags' und 'quelle'. Wir bauen
    # ein neues OrderedDict-aequivalent (dict in Python 3.7+ behaelt
    # Insertion-Order) mit gezielter Positionierung.
    new_data: dict[str, Any] = {}
    inserted = False
    for key, value in data.items():
        if key == "readiness_qb_refs":
            # Wird neu gesetzt, alten Eintrag ueberspringen.
            continue
        new_data[key] = value
        if key == "tags" and not inserted:
            new_data["readiness_qb_refs"] = list(new_refs)
            inserted = True
    if not inserted:
        # Kein tags-Feld? Dann nach 'kategorie' einfuegen.
        rebuilt: dict[str, Any] = {}
        placed = False
        for key, value in new_data.items():
            rebuilt[key] = value
            if key == "kategorie" and not placed:
                rebuilt["readiness_qb_refs"] = list(new_refs)
                placed = True
        if not placed:
            # Fallback: am Ende anhaengen (Schema akzeptiert).
            rebuilt["readiness_qb_refs"] = list(new_refs)
        new_data = rebuilt

    if dry_run:
        return ("set", True)

    new_yaml = yaml.safe_dump(
        new_data,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=120,
    )
    path.write_text(new_yaml, encoding="utf-8")
    return ("set", True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--atlas-root",
        type=Path,
        default=_default_atlas_root(),
        help="Pfad zu apps/backend/atlas/ (Default: relativ zu Skript).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Nur anzeigen, was geschrieben wuerde; keine Files anfassen.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Auch ueber existierende readiness_qb_refs schreiben (Default: skip).",
    )
    args = parser.parse_args()

    atlas_pflichten = args.atlas_root / "pflichten"
    if not atlas_pflichten.is_dir():
        print(
            f"FEHLER: {atlas_pflichten} ist kein Verzeichnis.",
            file=sys.stderr,
        )
        return 1

    counts = {"set": 0, "skip-existing": 0, "noop": 0, "error": 0, "not-found": 0}

    for pflicht_id, refs in TOP30_MAPPING.items():
        path = _find_yaml_by_id(atlas_pflichten, pflicht_id)
        if path is None:
            print(f"  NICHT GEFUNDEN: {pflicht_id}.yaml", file=sys.stderr)
            counts["not-found"] += 1
            continue

        action, changed = _process_file(path, refs, args.dry_run, args.force)
        counts[action] += 1
        marker = "[DRY]" if args.dry_run and changed else ""
        if action == "set":
            print(f"  set    {marker} {pflicht_id} -> {refs}")
        elif action == "skip-existing":
            print(f"  skip   (already-set) {pflicht_id}")
        elif action == "error":
            print(f"  error  {pflicht_id}", file=sys.stderr)

    print()
    print("Zusammenfassung:")
    print(f"  Mappings gesetzt:           {counts['set']}")
    print(f"  Mappings unveraendert:      {counts['noop']}")
    print(f"  Mappings uebersprungen:     {counts['skip-existing']}")
    print(f"  Pflicht-YAML nicht gefunden: {counts['not-found']}")
    print(f"  Fehler:                     {counts['error']}")

    if counts["error"] > 0 or counts["not-found"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
