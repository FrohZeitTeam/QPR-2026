"""Atlas-Loader: liest qm-research-YAMLs in ein In-Memory-Repository (Issue #245).

Erwartet die qm-research-Dateien unter $ATLAS_PATH (Default: apps/backend/atlas/
als git-Submodule). Schema-Validierung läuft beim Boot — harte Fehler kein Silent-Skip.

Templates (File-Infrastructure):
    Pro Pflicht koennen unter ``atlas/templates/{pflicht_id}/{kind}.{ext}`` Dateien
    abgelegt werden (HTML/DOCX/PDF). Beim Boot scannt der Loader das Verzeichnis
    und baut einen In-Memory-Index ``templates_by_pflicht_id``. Neue Vorlagen via
    ``sync_atlas.sh`` ohne Code-Deploy einspielbar.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from app.atlas.models import Pflicht


# Erlaubte Template-Arten (kind) und Formate. Werden im Loader gegen den
# Dateinamen geprueft — unbekannte Kinds landen NICHT im Index (silent skip
# + Log-Warnung), damit ein verirrtes README.md/.gitkeep nicht den Boot bricht.
_ALLOWED_TEMPLATE_KINDS: frozenset[str] = frozenset({
    "aushang", "sop", "nachweis", "formular", "konzept", "infoblatt", "stub",
})
_ALLOWED_TEMPLATE_FORMATS: frozenset[str] = frozenset({"html", "pdf", "docx"})

# Default-Verzeichnis fuer den Stub-Fallback ("Vorlage fehlt" -> generischer Stub).
_DEFAULT_TEMPLATE_DIR = "_default"


@dataclass(frozen=True)
class TemplateInfo:
    """Metadaten + Pfad zu einer einzelnen Atlas-Template-Datei.

    Wird vom API-Layer in ``download_url`` umgewandelt — wir geben hier KEIN
    URL-Feld, damit das Schema unabhaengig vom Routing-Prefix bleibt (Tests
    benutzen ggf. einen anderen Pfad).
    """

    pflicht_id: str
    kind: str
    format: str
    dateiname: str
    datei_pfad: Path
    titel: str
    variablen: tuple[str, ...] = ()
    last_review: str | None = None
    quelle: str | None = None


DEFAULT_ATLAS_PATH = Path(os.environ.get(
    "ATLAS_PATH",
    str(Path(__file__).resolve().parent.parent.parent / "atlas"),
))

# Reifegrade die im Live-Cockpit sichtbar sein duerfen (ADR 0005).
# 'entwurf' = KI-recherchiert, juristisch UNGEPRUEFT — bleibt unsichtbar.
LIVE_REIFEGRADE: frozenset[str] = frozenset({"review", "freigegeben"})


def _reife_of(p: Pflicht) -> str:
    """Liest atlas_reife aus dem (verschachtelten) status-Block der Pflicht.

    Pflicht.model_config erlaubt extra="allow" und die Schema-Datei legt
    status.atlas_reife als verschachteltes Feld ab — die Pflicht selbst hat
    aber kein Pydantic-Feld dafuer. Wir lesen pragmatisch aus dem extra-
    Block, mit Fallback 'entwurf'. So funktioniert der Filter auch bei
    aelteren YAMLs ohne Feld."""
    extra = getattr(p, "__pydantic_extra__", None) or {}
    status_block = extra.get("status") if isinstance(extra, dict) else None
    if isinstance(status_block, dict):
        val = status_block.get("atlas_reife")
        if isinstance(val, str):
            return val
    return "entwurf"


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
        # ADR 0005: Reife-Filter-Modus. 'live' (Default) blendet 'entwurf' aus,
        # 'all' liefert alle Pflichten (Admin-/R&D-Override). Wird vom Loader
        # aus settings.atlas_reife_filter gesetzt.
        self.reife_filter_mode: str = "live"
        # Template-File-Index (Atlas-Template-File-Infrastructure).
        # Pro pflicht_id eine Liste der dort gefundenen Templates. Pflichten
        # ohne Eintrag bekommen via API eine LEERE Liste — kein 404, weil das
        # nur Tenant-Leak waere ("welche Pflicht hat Vorlage" != "existiert
        # Pflicht").
        self.templates_by_pflicht_id: dict[str, list[TemplateInfo]] = {}
        # Generischer Default-Stub (Fallback). None wenn _default/ nicht
        # existiert (sehr alter Atlas-Snapshot).
        self.default_template: TemplateInfo | None = None

    @property
    def pflichten(self) -> list[Pflicht]:
        return list(self.pflichten_by_id.values())

    @property
    def master_pflichten(self) -> list[Pflicht]:
        """Live-gefilterte Pflichten fuer UI / Cockpit / Inferenz-Engine.

        ADR 0005: liefert nur Pflichten mit ``atlas_reife in {review,
        freigegeben}`` UND ohne ``alias_of`` (Aliase werden im UI nicht
        gerendert). Wer Entwurfs-Pflichten sehen will (R&D-Dashboard, Admin-
        Stats, Tests), muss ``get_all_including_entwurf()`` aufrufen.

        Override fuer ganze Prozesse via Settings: ``atlas_reife_filter='all'``
        setzt ``reife_filter_mode='all'`` und schaltet den Filter komplett ab —
        nur in Dev/R&D verwenden, NIE im Produkt-UI."""
        if self.reife_filter_mode == "all":
            return [p for p in self.pflichten if p.alias_of is None]
        return [
            p for p in self.pflichten
            if p.alias_of is None and _reife_of(p) in LIVE_REIFEGRADE
        ]

    def get_all_including_entwurf(self) -> list[Pflicht]:
        """Alle Master-Pflichten OHNE Reife-Filter — fuer Admin/R&D.

        Aliase (alias_of != None) werden weiterhin ausgeblendet, weil sie nur
        Duplikat-Marker sind und in keiner UI-Liste auftauchen sollen.
        Verwende diese Methode ausschliesslich in Admin-Endpoints,
        R&D-Statistiken und Migrations-Scripten. NIEMALS aus User-facing
        Endpoints (Cockpit, Chat, Generator)."""
        return [p for p in self.pflichten if p.alias_of is None]

    def reife_stats(self) -> dict[str, int]:
        """Liefert Verteilung der Reifegrade ueber alle Master-Pflichten.

        Keys: 'entwurf', 'review', 'freigegeben', 'ueberarbeitung', 'gesamt'.
        Genutzt vom R&D-Dashboard und vom /api/admin/atlas/reife-stats-Endpoint,
        um sichtbar zu machen, wie viel des Atlas noch ungepruefter Entwurf ist.
        'ueberarbeitung' = Re-Verifikation fand einen Fehler (v0.3.0)."""
        out = {"entwurf": 0, "review": 0, "freigegeben": 0, "ueberarbeitung": 0}
        masters = self.get_all_including_entwurf()
        for p in masters:
            r = _reife_of(p)
            if r in out:
                out[r] += 1
        out["gesamt"] = len(masters)
        return out

    def get(self, pflicht_id: str) -> Pflicht | None:
        return self.pflichten_by_id.get(pflicht_id)

    def by_kategorie(self, kategorie: str) -> list[Pflicht]:
        return [p for p in self.master_pflichten if p.kategorie == kategorie]

    def get_tier(self, pflicht_id: str) -> str | None:
        """Liefert 'A' | 'B' | 'C' oder None — Letzteres bedeutet:
        Pflicht steht (noch) nicht im Long-List-Inventar oder hat dort
        kein tier-Feld. UI rendert dann „—"."""
        return self.tier_by_pflicht_id.get(pflicht_id)

    def get_effective_reife(
        self,
        pflicht_id: str,
        override_map: dict[str, str] | None = None,
    ) -> str:
        """Effektive Reife = Override (DB) WENN vorhanden, sonst YAML-Wert.

        Der Loader selbst kennt die DB nicht — wir lassen den Caller den
        Override-Snapshot (``override_map``) hereinreichen. So bleibt das
        Atlas-Repo testbar (keine DB-Session noetig) und Caller die nur den
        YAML-Wert wollen koennen ``override_map=None`` reichen (= reines
        YAML-Verhalten).

        Args:
            pflicht_id: Atlas-Slug.
            override_map: Optionales Mapping ``{pflicht_id: override_reife}``,
                z.B. aus ``atlas_reife_override_repository.all_as_map(db)``.

        Returns:
            Einer der Werte ``entwurf|review|freigegeben``. Unbekannte
            Pflicht-IDs geben ``entwurf`` zurueck (gleicher Fallback wie
            ``_reife_of`` — kein Crash).
        """
        if override_map:
            ov = override_map.get(pflicht_id)
            if ov is not None:
                return ov
        p = self.pflichten_by_id.get(pflicht_id)
        if p is None:
            return "entwurf"
        return _reife_of(p)

    def templates_for_pflicht(self, pflicht_id: str) -> list[TemplateInfo]:
        """Liefert alle Templates fuer eine Pflicht.

        Bewusst leere Liste statt Exception fuer unbekannte Pflichten — die
        Atlas-API ruft das im Detail-Endpoint auf und soll dort kein 404
        wegen fehlender Vorlage werfen. Das ``_default``-Sprungbrett (Stub)
        wird NICHT automatisch eingemischt — die UI entscheidet bewusst, wann
        sie "Stub verfuegbar" anzeigt (siehe ``default_template``).
        """
        return list(self.templates_by_pflicht_id.get(pflicht_id, ()))


def load_atlas(
    atlas_path: Path | None = None,
    strict: bool = True,
    reife_filter_mode: str | None = None,
) -> AtlasRepository:
    """Lädt den Atlas (Pflichten + Vocabulary + Version-Pin).

    Args:
        atlas_path: Pfad zum qm-research-Mount (Default: ATLAS_PATH env var).
        strict: Wenn True, hartes Failen bei Schema-Verstößen.
        reife_filter_mode: 'live' (Default — nur review+freigegeben sichtbar)
            oder 'all' (Override fuer R&D/Admin). Bei None wird
            settings.atlas_reife_filter gezogen — lazy Import um zirkulaere
            Importe in den Tests zu vermeiden.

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
    if reife_filter_mode is None:
        try:
            from app.core.settings import settings as _settings
            reife_filter_mode = _settings.atlas_reife_filter
        except Exception:
            reife_filter_mode = "live"
    repo.reife_filter_mode = reife_filter_mode if reife_filter_mode in ("live", "all") else "live"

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

    # Templates-Index: nicht-fatal, auch ohne strict — neue Templates sollen
    # auch in alten Atlas-Snapshots ohne templates/ noch tolerant geladen
    # werden (leere Map ist legitim).
    _load_templates_index(p, repo, strict=strict)

    return repo


def _load_templates_index(
    atlas_path: Path, repo: AtlasRepository, *, strict: bool,
) -> None:
    """Scannt ``atlas/templates/`` und befuellt ``repo.templates_by_pflicht_id``.

    Datei-Namens-Konvention: ``templates/{pflicht_id}/{kind}.{ext}`` plus eine
    ``_meta.yaml`` pro Pflicht-Verzeichnis mit ``titel``, ``variablen``,
    ``last_review`` etc. Dateien ohne passendes ``_meta``-Item werden tolerant
    aufgenommen mit Auto-Titel (= "{pflicht_id} / {kind}"), damit eine schnell
    drangelegte Vorlage ohne YAML-Pflege auch sofort downloadbar ist.
    """
    templates_root = atlas_path / "templates"
    if not templates_root.exists():
        return

    for entry in sorted(templates_root.iterdir()):
        if not entry.is_dir():
            continue
        if entry.name.startswith(".") or entry.name in {"__pycache__"}:
            continue

        pflicht_id = entry.name
        meta_path = entry / "_meta.yaml"
        meta_items: dict[tuple[str, str], dict[str, Any]] = {}
        if meta_path.exists():
            try:
                meta_doc = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
            except Exception:
                meta_doc = {}
            if isinstance(meta_doc, dict):
                for item in meta_doc.get("templates") or []:
                    if not isinstance(item, dict):
                        continue
                    k = (item.get("kind"), item.get("format"))
                    if k[0] and k[1]:
                        meta_items[k] = item

        items_for_pflicht: list[TemplateInfo] = []
        for f in sorted(entry.iterdir()):
            if not f.is_file():
                continue
            if f.name.startswith("_") or f.name.startswith("."):
                continue
            stem, _, ext = f.name.rpartition(".")
            if not stem or not ext:
                continue
            kind = stem.lower()
            fmt = ext.lower()
            if kind not in _ALLOWED_TEMPLATE_KINDS or fmt not in _ALLOWED_TEMPLATE_FORMATS:
                # Unbekannte Kind/Format-Kombi tolerieren, damit z.B. eine
                # versehentliche `.txt`-Notiz nicht den Boot bricht. In strict
                # waere das hartes Failen denkbar — wir folgen aber bewusst
                # dem Pflichten-Loader, der ebenfalls fortfaehrt und Fehler
                # in errors[] sammelt. Templates sind kein Boot-Kriterium.
                continue

            meta_item = meta_items.get((kind, fmt)) or {}
            titel = str(meta_item.get("titel") or f"{pflicht_id} / {kind}")
            variablen = tuple(meta_item.get("variablen") or [])
            last_review = meta_item.get("last_review")
            quelle = meta_item.get("quelle")

            info = TemplateInfo(
                pflicht_id=pflicht_id,
                kind=kind,
                format=fmt,
                dateiname=f.name,
                datei_pfad=f,
                titel=titel,
                variablen=variablen,
                last_review=str(last_review) if last_review is not None else None,
                quelle=str(quelle) if quelle is not None else None,
            )

            if pflicht_id == _DEFAULT_TEMPLATE_DIR:
                # Erstes Treffer-Template wird Default-Stub. Spaetere ueberschreiben
                # NICHT, damit man stub.html eindeutig als Fallback markieren
                # kann und nicht versehentlich ein zweites File den Stub stiehlt.
                if repo.default_template is None:
                    repo.default_template = info
            else:
                items_for_pflicht.append(info)

        if items_for_pflicht and pflicht_id != _DEFAULT_TEMPLATE_DIR:
            repo.templates_by_pflicht_id[pflicht_id] = items_for_pflicht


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
