"""Mappen-Snapshot-Service — friert den aktuellen Mappen-Stand als ZIP ein (Issue #272).

Verantwortlich fuer:

* Erzeugen eines ZIP-Archivs mit allen aktiven Dokument-Dateien plus
  ``manifest.json`` (Erstellzeitpunkt, Org-Name, Item-Liste).
* Persistieren des Snapshot-Records (``mappe_snapshots``).
* Auto-Rotation: pro Org max. 10 Snapshots; aelteste werden geloescht inkl.
  ihrer ZIP-Datei.

Tenant-Isolation
----------------
``org_id`` ist nicht-optional und stammt aus dem ``CurrentContext`` (Cookie).
Der ZIP-Pfad wird hier konstruiert (``app/static/snapshots/{org_id}/{id}.zip``)
und kann NICHT aus dem Request-Body beeinflusst werden.

Storage-Layout
--------------
Wir verwenden ``app/static/snapshots/<org_id>/<snapshot_id>.zip`` (relativ
zum Repo/Backend-Root). Die Bytes der Dokumente werden aus ``document_storage``
gelesen — bei Verschluesselung at-rest liefert das Klartext-Bytes, damit der
Snapshot **eigenstaendig** lesbar bleibt (das ist Sinn des Snapshots: ohne
KMS-Key wieder oeffnen koennen).
"""
from __future__ import annotations

import json
import os
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.mappe_snapshot import MappeSnapshot
from app.repositories import document_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services import document_storage


# Pro Org maximale Anzahl Snapshots. Aeltere werden beim Erstellen geloescht.
MAX_SNAPSHOTS_PER_ORG = 10

# Basis-Verzeichnis (relativ zum Backend-Root) — wird beim Schreiben angelegt.
_SNAPSHOT_BASE_DIR = Path("app/static/snapshots")


def _snapshot_dir_for_org(org_id: int) -> Path:
    """Verzeichnis fuer Org-Snapshots — wird angelegt wenn noch nicht da."""
    target = _SNAPSHOT_BASE_DIR / str(org_id)
    target.mkdir(parents=True, exist_ok=True)
    return target


def _zip_path_for(org_id: int, snapshot_id: int) -> Path:
    return _snapshot_dir_for_org(org_id) / f"{snapshot_id}.zip"


def _safe_filename(name: str) -> str:
    """Saeubert Dateinamen fuer den Pfad innerhalb des ZIP.

    Schraegstriche und Backslashes wuerden beim Entpacken Phantom-Unterordner
    erzeugen — defensiv ersetzen. Keine Hash-Pruefung; der Snapshot ist ein
    1:1-Abzug der Original-Uploads.
    """
    return name.replace("/", "-").replace("\\", "-")


def _prune_old_snapshots(db: Session, org_id: int) -> None:
    """Loescht die aeltesten Snapshots, sodass max. ``MAX_SNAPSHOTS_PER_ORG``
    je Org uebrig bleiben. Loescht auch die zugehoerigen ZIP-Dateien.

    Wird **nach** erfolgreichem Build des neuen Snapshots aufgerufen — sonst
    verlieren wir alte Snapshots, wenn der Build crasht (Disk full, Storage
    down). Die Reihenfolge "erst bauen, dann rotieren" stellt sicher, dass
    der Nutzer nie ersatzlos Snapshots verliert, wenn etwas schiefgeht.
    """
    snapshots = (
        db.query(MappeSnapshot)
        .filter(MappeSnapshot.org_id == org_id)
        .order_by(MappeSnapshot.created_at.desc(), MappeSnapshot.id.desc())
        .all()
    )
    # Da Rotation NACH Insert laeuft, behalten wir genau MAX und loeschen alles
    # ab Index MAX (die aeltesten).
    overflow = snapshots[MAX_SNAPSHOTS_PER_ORG:]
    for old in overflow:
        _delete_snapshot_file(old.zip_path)
        db.delete(old)
    if overflow:
        db.flush()


def _delete_snapshot_file(rel_path: str | None) -> None:
    """Loescht eine Snapshot-Datei (best-effort, kein Fehler wenn weg)."""
    if not rel_path:
        return
    try:
        p = Path(rel_path)
        if p.is_absolute():
            target = p.resolve()
        else:
            target = Path(rel_path).resolve()
        # Sicherheits-Gurt: niemals ausserhalb des Snapshot-Basisverzeichnisses loeschen.
        base = _SNAPSHOT_BASE_DIR.resolve()
        try:
            target.relative_to(base)
        except ValueError:
            return
        target.unlink()
    except FileNotFoundError:
        return
    except OSError:
        return


def _collect_active_docs(db: Session, org_id: int) -> list[Document]:
    """Liefert alle nicht-geloeschten Dokumente der Org (alle Status, alle QBs)."""
    return document_repository.list_docs(db, org_id)


def _manifest_for(
    *,
    snapshot_id: int,
    org_name: str,
    created_at: datetime,
    label: str | None,
    items: list[dict],
) -> bytes:
    """Erzeugt das ``manifest.json`` als Bytes (UTF-8, indented)."""
    manifest = {
        "snapshot_id": snapshot_id,
        "created_at": created_at.isoformat(),
        "org_name": org_name,
        "label": label,
        "item_count": len(items),
        "items": items,
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")


def build_snapshot(
    db: Session,
    *,
    org_id: int,
    user_id: int | None,
    label: str | None = None,
) -> MappeSnapshot:
    """Erstellt einen neuen Mappen-Snapshot fuer ``org_id``.

    Ablauf:
      1. Org laden (fuer org_name im Manifest).
      2. Aktive Dokumente sammeln (alle, deleted_at IS NULL).
      3. DB-Eintrag anlegen (ohne size/path) → ID generieren lassen.
      4. ZIP unter ``app/static/snapshots/{org_id}/{id}.zip`` schreiben:
         - ``manifest.json`` (UTF-8)
         - pro Item: ``{titel-safe}__{id}.{ext}`` mit den Klartext-Bytes
      5. ``zip_path`` / ``size_bytes`` / ``item_count`` setzen, commit.
      6. Rotation NACH erfolgreichem Commit: aelteste Snapshots ueber MAX
         hinaus loeschen. Crasht der Build vorher, bleiben alte Snapshots
         erhalten — der Nutzer verliert nichts ersatzlos.

    Idempotenz wird **nicht** garantiert — jeder Aufruf erzeugt einen neuen
    Snapshot. Das ist Absicht (manueller Cut-Off).

    Returns:
        Den persistierten ``MappeSnapshot`` (mit ID + zip_path).
    """
    org = get_organization_by_id(db, org_id)
    org_name = org.name if org is not None else ""

    docs = _collect_active_docs(db, org_id)
    now = datetime.utcnow()

    snapshot = MappeSnapshot(
        org_id=org_id,
        created_at=now,
        created_by=user_id,
        label=(label or None),
        zip_path="",  # wird gleich gesetzt — Path braucht ID
        size_bytes=0,
        item_count=0,
    )
    db.add(snapshot)
    db.flush()  # ID generieren

    zip_target = _zip_path_for(org_id, snapshot.id)
    items_meta: list[dict] = []

    try:
        with zipfile.ZipFile(zip_target, "w", zipfile.ZIP_DEFLATED) as zf:
            for doc in docs:
                clean_fn = _safe_filename(doc.original_filename or f"dokument_{doc.id}")
                # Pflicht-/Slot-Zuordnung: wir verwenden bevorzugt ``slot_key``,
                # fallback auf ``qb_key`` — beide sind optional.
                pflicht_id = doc.slot_key or doc.qb_key or ""
                inner_name = f"{doc.id:06d}_{clean_fn}"
                try:
                    with document_storage.open_stream(doc.storage_key) as f:
                        data = f.read()
                    zf.writestr(inner_name, data)
                except FileNotFoundError:
                    # Fehlende Quell-Datei: Hinweisdatei statt Hard-Fail —
                    # der Snapshot bleibt nuetzlich, der Bruch ist dokumentiert.
                    zf.writestr(
                        inner_name + ".missing.txt",
                        f"Quell-Datei nicht gefunden: {doc.storage_key}\n",
                    )
                items_meta.append({
                    "titel": doc.title,
                    "pflicht_id": pflicht_id,
                    "dateipfad": inner_name,
                })

            # Manifest am Ende (kennt die finale Item-Liste).
            manifest_bytes = _manifest_for(
                snapshot_id=snapshot.id,
                org_name=org_name,
                created_at=now,
                label=snapshot.label,
                items=items_meta,
            )
            zf.writestr("manifest.json", manifest_bytes)
    except Exception:
        # Best-effort cleanup; DB rollback uebernimmt der Aufrufer/Endpoint.
        try:
            zip_target.unlink()
        except OSError:
            pass
        db.delete(snapshot)
        db.flush()
        raise

    size = zip_target.stat().st_size
    snapshot.zip_path = str(zip_target.as_posix())
    snapshot.size_bytes = size
    snapshot.item_count = len(items_meta)
    db.commit()
    db.refresh(snapshot)
    # Rotation NACH erfolgreichem Build — sonst verlieren wir alte Snapshots,
    # wenn der Build crasht.
    _prune_old_snapshots(db, org_id)
    db.commit()
    return snapshot


def list_snapshots(db: Session, org_id: int) -> list[MappeSnapshot]:
    """Snapshots der Org, neueste zuerst."""
    return (
        db.query(MappeSnapshot)
        .filter(MappeSnapshot.org_id == org_id)
        .order_by(MappeSnapshot.created_at.desc(), MappeSnapshot.id.desc())
        .all()
    )


def get_snapshot(db: Session, *, snapshot_id: int, org_id: int) -> MappeSnapshot | None:
    """Snapshot per ID, hart org-scoped (fremde Org → None)."""
    return (
        db.query(MappeSnapshot)
        .filter(MappeSnapshot.id == snapshot_id, MappeSnapshot.org_id == org_id)
        .one_or_none()
    )


def delete_snapshot(db: Session, snapshot: MappeSnapshot) -> None:
    """Loescht Snapshot inkl. ZIP-Datei (best-effort)."""
    _delete_snapshot_file(snapshot.zip_path)
    db.delete(snapshot)
    db.commit()


def resolve_zip_path(snapshot: MappeSnapshot) -> Path | None:
    """Loest den gespeicherten Pfad sicher relativ zum Snapshot-Basisverzeichnis auf.

    Defense-in-Depth: selbst wenn ein zukuenftiger Bug den Pfad manipulierbar
    machte, verbietet diese Funktion alles ausserhalb des Snapshot-Roots.
    """
    if not snapshot.zip_path:
        return None
    base = _SNAPSHOT_BASE_DIR.resolve()
    candidate = Path(snapshot.zip_path)
    if candidate.is_absolute():
        target = candidate.resolve()
    else:
        target = (Path.cwd() / candidate).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        return None
    if not target.exists():
        return None
    return target


__all__ = [
    "MAX_SNAPSHOTS_PER_ORG",
    "build_snapshot",
    "list_snapshots",
    "get_snapshot",
    "delete_snapshot",
    "resolve_zip_path",
]
