#!/usr/bin/env python3
"""Atlas-Schema-Validator (CI-Hard-Gate, Issue #293).

Lädt jede atlas/pflichten/<kategorie>/*.yaml und validiert sie gegen
apps/backend/atlas/pflichten/_schema.json. Bricht mit Exit-Code 1 ab,
wenn auch nur eine Datei das Schema verletzt — verhindert kaputte
Atlas-Releases in der CI.

Ausnahmen (werden uebersprungen):
  - _index.yaml       (Inventar, kein Pflicht-Eintrag)
  - _schema.json      (das Schema selbst)
  - Dateien beginnend mit "_"

Aufruf:
  python apps/backend/scripts/validate_atlas_schema.py
  python apps/backend/scripts/validate_atlas_schema.py --atlas-root <pfad>

Exit-Codes:
  0  alle Pflichten valide
  1  >=1 Schema-Verletzung gefunden
  2  Bootstrap-Fehler (Schema fehlt, Dependency fehlt, etc.)
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("FEHLER: PyYAML nicht installiert (pip install PyYAML).", file=sys.stderr)
    sys.exit(2)

try:
    from jsonschema import Draft202012Validator
except ImportError:
    print("FEHLER: jsonschema nicht installiert (pip install jsonschema).", file=sys.stderr)
    sys.exit(2)


def _coerce_dates(value: Any) -> Any:
    """YAML coerced 'YYYY-MM-DD' literals zu datetime.date — fuer JSON-Schema
    (Type 'string', format 'date') wieder zu ISO-Strings zuruecksetzen.
    Rekursiv ueber Dicts/Listen."""
    if isinstance(value, _dt.datetime):
        return value.isoformat()
    if isinstance(value, _dt.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _coerce_dates(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_coerce_dates(v) for v in value]
    return value


def _default_atlas_root() -> Path:
    # Repo-Root/apps/backend/atlas relativ zum Skript.
    here = Path(__file__).resolve()
    # scripts/validate_atlas_schema.py -> apps/backend/scripts -> apps/backend
    return here.parent.parent / "atlas"


def main() -> int:
    parser = argparse.ArgumentParser(description="Atlas-Pflichten gegen _schema.json validieren.")
    parser.add_argument(
        "--atlas-root",
        type=Path,
        default=_default_atlas_root(),
        help="Pfad zum atlas/-Ordner (Default: apps/backend/atlas).",
    )
    args = parser.parse_args()

    atlas_root: Path = args.atlas_root
    pflichten_dir = atlas_root / "pflichten"
    schema_path = pflichten_dir / "_schema.json"

    if not pflichten_dir.is_dir():
        print(f"FEHLER: pflichten-Dir nicht gefunden: {pflichten_dir}", file=sys.stderr)
        return 2
    if not schema_path.is_file():
        print(f"FEHLER: _schema.json nicht gefunden: {schema_path}", file=sys.stderr)
        return 2

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    yaml_files = sorted(p for p in pflichten_dir.rglob("*.yaml") if not p.name.startswith("_"))
    if not yaml_files:
        print(f"FEHLER: keine Pflicht-YAMLs unter {pflichten_dir} gefunden.", file=sys.stderr)
        return 2

    error_count = 0
    file_count = 0
    # ADR 0005: Reifegrad-Verteilung zaehlen — fuer R&D-Dashboard und
    # CI-Sichtbarkeit ("wie viele Pflichten sind noch entwurf?").
    reife_counts: dict[str, int] = {"entwurf": 0, "review": 0, "freigegeben": 0}
    reife_missing = 0

    for yaml_file in yaml_files:
        file_count += 1
        try:
            data = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            error_count += 1
            rel = yaml_file.relative_to(atlas_root)
            # GitHub-Actions-Format fuer Inline-Annotation:
            print(f"::error file={yaml_file}::YAML-Parse-Fehler in {rel}: {exc}")
            continue

        if data is None:
            error_count += 1
            rel = yaml_file.relative_to(atlas_root)
            print(f"::error file={yaml_file}::Leere YAML-Datei: {rel}")
            continue

        data = _coerce_dates(data)
        violations = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
        if violations:
            rel = yaml_file.relative_to(atlas_root)
            for err in violations:
                error_count += 1
                path = "/".join(str(p) for p in err.absolute_path) or "<root>"
                print(f"::error file={yaml_file}::{rel} :: {path}: {err.message}")

        # Reife-Statistik (auch bei Schema-Verletzungen weiterzaehlen — wir
        # brauchen das fuer das R&D-Dashboard unabhaengig vom Pass/Fail).
        status_block = data.get("status") if isinstance(data, dict) else None
        reife = status_block.get("atlas_reife") if isinstance(status_block, dict) else None
        if reife in reife_counts:
            reife_counts[reife] += 1
        else:
            reife_missing += 1

    print(f"\nAtlas-Schema-Validate: {file_count} Datei(en) geprueft, {error_count} Verletzung(en).")
    print(
        "Reifegrad-Verteilung (ADR 0005): "
        f"entwurf={reife_counts['entwurf']}, "
        f"review={reife_counts['review']}, "
        f"freigegeben={reife_counts['freigegeben']}, "
        f"missing={reife_missing}"
    )
    if error_count:
        print("FEHLGESCHLAGEN — Schema-Verletzungen blockieren CI (Issue #293).", file=sys.stderr)
        return 1
    print("OK — alle Pflichten valide.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
