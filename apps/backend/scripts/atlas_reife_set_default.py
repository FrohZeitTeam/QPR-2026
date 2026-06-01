#!/usr/bin/env python3
"""Atlas-Reifegrad-Migration (ADR 0005).

Stellt sicher, dass JEDE Pflicht-YAML unter apps/backend/atlas/pflichten/
ein Feld ``status.atlas_reife`` besitzt. Pflichten ohne Feld bekommen
``entwurf`` gesetzt.

Pragmatisches Bootstrap fuer das Live-Cockpit: damit der Live-Filter nicht
auf einem leeren Atlas sitzt, hebt das Script eine kuratierte Liste von
P0-Pflichten (Workshop Tier-A + Tier-B Sicherungs-Tracks) auf
``atlas_reife: review``. Diese Pflichten sind im Cockpit mit Disclaimer
sichtbar, bis ein Jurist final ``freigegeben`` setzt.

Aufruf:
  python apps/backend/scripts/atlas_reife_set_default.py
  python apps/backend/scripts/atlas_reife_set_default.py --atlas-root <pfad>
  python apps/backend/scripts/atlas_reife_set_default.py --dry-run

Exit-Codes:
  0  OK (alle YAMLs haben jetzt atlas_reife)
  1  Hard-Fehler (z. B. YAML kaputt, status-Block fehlt komplett)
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


# Workshop-konsolidierte Tier-A-Pflichten (Launch-Day-Bundle, 22 + Aliase) plus
# Tier-B-Sicherungs-Tracks die der Workshop ausdruecklich als Tag-1-relevant
# einstuft (#23-#30, siehe scope/workshop-p0-top30.md §6 Frage 2).
# Pragmatik: ca. 30 IDs auf "review" anheben, damit das Live-Cockpit bei
# Launch nicht leer ist. ALLE bleiben juristisch UNGEPRUEFT bis Freigabe.
P0_REVIEW_IDS: frozenset[str] = frozenset({
    # Tier-A (Launch-Day, Workshop §2)
    "versorgungsvertrag-72-sgbxi",
    "rolle-pdl-bestellung-§71-sgb-xi",
    "rolle-pdl-stellvertretung",
    "tariftreue-nachweis-72-sgbxi",
    "ik-nummer-beantragen",
    "erreichbarkeit-24-7",
    "bgw-anmeldung-gruendung",
    "rolle-pflegefachkraft-vorbehaltene-taetigkeiten-§4-pflbg",
    "pflegevertrag-mit-klienten",
    "pflegedokumentation-vollstaendigkeit",
    "schweigepflicht-203-stgb",
    "abrechnungsbetrug-strafrecht",
    "ifsg-hygieneplan-§36",
    "ifsg-§20-9a-masern-nachweis-einstellung",  # Master-ID im Repo fuer masern-nachweis-einstellung
    "arbschg-gefaehrdungsbeurteilung-§5",
    "biostoffv-gefaehrdungsbeurteilung-pflege",
    "internes-qm-system-113-sgbxi",
    "expertenstandard-dekubitusprophylaxe-dnqp",
    "rolle-dsb-bestellung-art37-dsgvo",
    "dsgvo-vvt-art30",
    "dsgvo-tom-art32",
    "dguv-v1-unterweisung-jaehrlich",
    # Weitere Tier-A aus inventar.yaml mit hohem Sanktionsrisiko (Workshop §6)
    "arbmedvv-pflichtvorsorge-pflege",
    "btmvv-aufbewahrung-dokumentation",
    "dguv-arbeitsunfall-anzeige-3tage",
    "dguv-v1-ersthelfer-quote",
    "dguv-v2-betriebsaerztliche-betreuung",
    "expertenstandard-sturzprophylaxe-dnqp",
    "qpr-mdk-pruefung-anlasslos",
    "beatmung-mpbetreibv-einweisung",
})


def _default_atlas_root() -> Path:
    here = Path(__file__).resolve()
    return here.parent.parent / "atlas"


def _process_file(path: Path, dry_run: bool) -> tuple[str, bool]:
    """Verarbeitet eine YAML-Datei.

    Returns:
        (action, changed) — action ist 'set-entwurf' | 'set-review' | 'noop' | 'error'.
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

    pid = data.get("id")
    status_block = data.get("status")
    if not isinstance(status_block, dict):
        # Schema verlangt status-Block; ohne ihn kann der Validator ohnehin
        # nicht durchlaufen. Wir setzen einen minimalen Block, damit die
        # Migration nicht den Atlas zerschiesst.
        status_block = {"vorlage_vorhanden": False, "in_produkt": False}
        data["status"] = status_block

    has_reife = "atlas_reife" in status_block
    current = status_block.get("atlas_reife")

    target_reife: str
    action: str
    if pid in P0_REVIEW_IDS:
        target_reife = "review"
        # Nicht ueberschreiben, wenn bereits 'freigegeben' (waere Downgrade).
        if current == "freigegeben":
            return ("noop", False)
        action = "set-review"
    else:
        target_reife = "entwurf"
        if has_reife and current in ("entwurf", "review", "freigegeben"):
            # Bereits gesetzt mit gueltigem Wert -> nicht ueberschreiben.
            return ("noop", False)
        action = "set-entwurf"

    if has_reife and current == target_reife:
        return ("noop", False)

    status_block["atlas_reife"] = target_reife
    if dry_run:
        return (action, True)

    # YAML zurueckschreiben — Block-Style + Unicode beibehalten.
    new_yaml = yaml.safe_dump(
        data,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=120,
    )
    path.write_text(new_yaml, encoding="utf-8")
    return (action, True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Migration: atlas_reife auf jeder Pflicht-YAML setzen.")
    parser.add_argument(
        "--atlas-root",
        type=Path,
        default=_default_atlas_root(),
        help="Pfad zum atlas/-Ordner (Default: apps/backend/atlas).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Nur anzeigen, was sich aendern wuerde, ohne YAMLs zu schreiben.",
    )
    args = parser.parse_args()

    atlas_root: Path = args.atlas_root
    pflichten_dir = atlas_root / "pflichten"
    if not pflichten_dir.is_dir():
        print(f"FEHLER: {pflichten_dir} nicht gefunden.", file=sys.stderr)
        return 1

    yaml_files = sorted(p for p in pflichten_dir.rglob("*.yaml") if not p.name.startswith("_"))
    if not yaml_files:
        print(f"Keine Pflicht-YAMLs unter {pflichten_dir}.", file=sys.stderr)
        return 1

    n_entwurf = n_review = n_noop = n_error = 0
    for f in yaml_files:
        action, _changed = _process_file(f, args.dry_run)
        if action == "set-entwurf":
            n_entwurf += 1
        elif action == "set-review":
            n_review += 1
        elif action == "noop":
            n_noop += 1
        elif action == "error":
            n_error += 1

    print(
        "Atlas-Reife-Migration:\n"
        f"  Geprueft     : {len(yaml_files)}\n"
        f"  -> entwurf   : {n_entwurf}\n"
        f"  -> review    : {n_review}\n"
        f"  unveraendert : {n_noop}\n"
        f"  Fehler       : {n_error}"
        + ("\n  (DRY-RUN — nichts geschrieben)" if args.dry_run else "")
    )
    return 0 if n_error == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
