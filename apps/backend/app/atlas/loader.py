"""Atlas-Loader: liest qm-research-YAMLs in ein In-Memory-Repository (Issue #245).

Erwartet die qm-research-Dateien unter $ATLAS_PATH (Default: apps/backend/atlas/
als git-Submodule). Schema-Validierung läuft beim Boot — harte Fehler kein Silent-Skip.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from app.atlas.models import Pflicht


DEFAULT_ATLAS_PATH = Path(os.environ.get(
    "ATLAS_PATH",
    str(Path(__file__).resolve().parent.parent.parent / "atlas"),
))


class AtlasRepository:
    """In-Memory-Repository aller Atlas-Pflichten + Profil-Vocabulary."""

    def __init__(self, atlas_path: Path):
        self.atlas_path = atlas_path
        self.pflichten_by_id: dict[str, Pflicht] = {}
        self.profil_vocabulary: dict[str, Any] = {}
        self.version: str = "unknown"
        self.version_meta: dict[str, str] = {}
        # Tier-Map kommt aus scope/inventar.yaml (Issue #253) — die einzelnen
        # Pflicht-YAMLs kennen ihr Tier NICHT, das ist eine Workshop-/Roadmap-
        # Klassifikation, die wir hier zusammenführen.
        self.tier_by_pflicht_id: dict[str, str] = {}

    @property
    def pflichten(self) -> list[Pflicht]:
        return list(self.pflichten_by_id.values())

    @property
    def master_pflichten(self) -> list[Pflicht]:
        """Alle Pflichten, die KEIN Alias sind (für UI-Anzeige)."""
        return [p for p in self.pflichten if p.alias_of is None]

    def get(self, pflicht_id: str) -> Pflicht | None:
        return self.pflichten_by_id.get(pflicht_id)

    def by_kategorie(self, kategorie: str) -> list[Pflicht]:
        return [p for p in self.master_pflichten if p.kategorie == kategorie]

    def get_tier(self, pflicht_id: str) -> str | None:
        """Liefert 'A' | 'B' | 'C' oder None — Letzteres bedeutet:
        Pflicht steht (noch) nicht im Long-List-Inventar oder hat dort
        kein tier-Feld. UI rendert dann „—"."""
        return self.tier_by_pflicht_id.get(pflicht_id)


def load_atlas(atlas_path: Path | None = None, strict: bool = True) -> AtlasRepository:
    """Lädt den Atlas (Pflichten + Vocabulary + Version-Pin).

    Args:
        atlas_path: Pfad zum qm-research-Mount (Default: ATLAS_PATH env var).
        strict: Wenn True, hartes Failen bei Schema-Verstößen.

    Raises:
        FileNotFoundError: Atlas nicht gefunden.
        jsonschema.ValidationError: bei strict + Schema-Verstoss.
    """
    p = atlas_path or DEFAULT_ATLAS_PATH
    if not p.exists():
        raise FileNotFoundError(
            f"Atlas-Pfad {p} existiert nicht. "
            f"Wurde qm-research als Submodule gemountet? Siehe Issue #245."
        )

    repo = AtlasRepository(p)

    # Schema
    schema_path = p / "pflichten" / "_schema.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Pflicht-Schema {schema_path} fehlt")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    # Profil-Vocabulary
    vocab_path = p / "scope" / "profil-vocabulary.yaml"
    if vocab_path.exists():
        repo.profil_vocabulary = yaml.safe_load(vocab_path.read_text(encoding="utf-8")) or {}

    # Inventar-Long-List → Tier-Map (Issue #253).
    # Datei darf fehlen (alte Atlas-Snapshots haben sie nicht) — dann ist
    # tier_by_pflicht_id leer und alle Pflichten landen im "—"-Bucket.
    inventar_path = p / "scope" / "inventar.yaml"
    if inventar_path.exists():
        try:
            inventar = yaml.safe_load(inventar_path.read_text(encoding="utf-8")) or []
        except Exception:
            inventar = []
        if isinstance(inventar, list):
            for entry in inventar:
                if not isinstance(entry, dict):
                    continue
                # Alias-Einträge erben das Tier vom Master — der Master steht
                # immer vorher in der Sortierung tier > prioritaet > id.
                pid = entry.get("id_vorschlag")
                tier = entry.get("tier")
                if not pid:
                    continue
                if tier in ("A", "B", "C"):
                    repo.tier_by_pflicht_id[pid] = tier
                else:
                    alias_of = entry.get("alias_of")
                    if alias_of and alias_of in repo.tier_by_pflicht_id:
                        repo.tier_by_pflicht_id[pid] = repo.tier_by_pflicht_id[alias_of]

    # VERSION-Datei (qm-research-Snapshot-Pin)
    version_path = p / "VERSION"
    if version_path.exists():
        version_meta: dict[str, str] = {}
        for line in version_path.read_text(encoding="utf-8").splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                version_meta[k.strip()] = v.strip()
        repo.version_meta = version_meta
        repo.version = version_meta.get("commit", "unknown")[:12]
    else:
        repo.version = repo.profil_vocabulary.get("version", "unknown")
        repo.version_meta = {}

    # Pflichten
    pflicht_files = sorted(p.glob("pflichten/**/*.yaml"))
    pflicht_files = [f for f in pflicht_files if f.name != "_index.yaml"]

    errors: list[str] = []
    for f in pflicht_files:
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            # Schema-Validierung — Dates normalisieren
            normalized = _normalize_dates(data)
            schema_errors = list(validator.iter_errors(normalized))
            if schema_errors:
                for e in schema_errors:
                    loc = "/".join(str(p) for p in e.absolute_path) or "<root>"
                    errors.append(f"{f.relative_to(p)} {loc}: {e.message}")
                if strict:
                    continue
            pflicht = Pflicht.model_validate(data)
            repo.pflichten_by_id[pflicht.id] = pflicht
        except Exception as e:
            errors.append(f"{f.relative_to(p)}: {e!r}")
            if strict:
                continue

    if errors and strict:
        raise RuntimeError(
            f"Atlas-Schema-Validierung fehlgeschlagen ({len(errors)} Fehler):\n"
            + "\n".join(f"  - {e}" for e in errors[:10])
            + (f"\n  ... +{len(errors)-10} weitere" if len(errors) > 10 else "")
        )

    return repo


def _normalize_dates(value: Any) -> Any:
    """PyYAML liefert ISO-Dates als datetime.date. JSON-Schema (format: date)
    erwartet str — rekursiv normalisieren für Validierung."""
    import datetime as _dt
    if isinstance(value, _dt.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _normalize_dates(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize_dates(v) for v in value]
    return value
