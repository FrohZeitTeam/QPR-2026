"""Dokument-First-Import — Massenupload + KI-Klassifikation (Issue #252).

Endpoints
---------
* ``POST /api/import/upload`` — multipart Upload (ZIP, PDF oder DOCX, max
  100 MB). Bei ZIP entpacken wir und klassifizieren JEDES Dokument einzeln.
  Antwort: ``{batch_id}``.
* ``GET /api/import/batches/{batch_id}`` — Status + Items inkl. KI-Vorschlag.
* ``PUT /api/import/items/{item_id}/bestaetigen`` — Item bestaetigen
  (mit optional uebersteuerter Pflicht-ID). Erzeugt Document-Datensatz.
* ``DELETE /api/import/items/{item_id}`` — Item ablehnen.

Tenant-Isolation
----------------
``ctx.org_id`` ist die einzige Quelle der org_id — niemals aus Body, Path
oder Query. Item-Zugriffe joinen ueber ``import_batches.org_id``.

Rollen
------
Mutierende Endpoints (Upload, Bestaetigen, Ablehnen) erfordern Rolle
``inhaber`` oder ``qmb``. GET ist fuer alle eingeloggten Org-Mitglieder
erlaubt.

Rate-Limit
----------
5 Batches/Stunde pro Org (verhindert versehentliches DoS auf die KI).
"""
from __future__ import annotations

import io
import logging
import mimetypes
import zipfile
from datetime import datetime

from fastapi import (
    APIRouter, Body, Depends, File, HTTPException, Request, UploadFile, status,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentContext, get_current_context, require_role
from app.db.session import get_db
from app.models.import_batch import ImportItem
from app.repositories import import_batch_repository as repo
from app.repositories import document_repository
from app.services import dokument_classifier, document_storage


router = APIRouter(prefix="/api/import", tags=["import"])
_logger = logging.getLogger("app.import")


# ── Limits & Konstanten ──────────────────────────────────────────────────────

# Hartes Upload-Limit aus der Issue-Spec — 100 MB pro Datei (ZIP/PDF/DOCX).
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
# Sicherheitsgrenze pro entpacktem ZIP-Member (Schutz vor Zip-Bomben).
MAX_ZIP_MEMBER_BYTES = 50 * 1024 * 1024
# Maximale Anzahl Items pro Batch (vermeidet endlose Batches).
MAX_ITEMS_PER_BATCH = 200
# Defense-in-depth (Issue #284): pypdf hat eine lange Historie von DoS-CVEs
# bei manipulierten PDFs (rekursive Outlines, riesige Seitenzahlen). Wir
# refusen alles >500 Seiten frueh, BEVOR pypdf das Dokument tiefer parst.
MAX_PDF_PAGES = 500
# Rate-Limit pro Org pro Stunde.
IMPORT_RATE_PER_HOUR = 5

# Erlaubte MIMEs auf Top-Level (Upload-Datei).
_ALLOWED_TOP_MIMES = frozenset({
    "application/zip",
    "application/x-zip-compressed",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
})

# Erlaubte MIMEs INNERHALB eines ZIPs — alles andere wird beim Entpacken
# uebersprungen (Bilder, EXE etc.). Wir heuristisieren ueber den Dateinamen,
# da ZIP-Member keinen MIME-Header haben.
_ALLOWED_INNER_EXTS = frozenset({".pdf", ".docx"})

_ZIP_SKIP_PREFIXES = ("__MACOSX", ".")


# ── Schemas ──────────────────────────────────────────────────────────────────


class UploadResponse(BaseModel):
    batch_id: int
    file_count: int


class ItemRead(BaseModel):
    id: int
    dateiname: str
    vorgeschlagene_pflicht_id: str | None
    confidence: float | None
    reasoning: str | None
    status: str
    dokument_id: int | None


class BatchRead(BaseModel):
    id: int
    status: str
    file_count: int
    classified_count: int
    confirmed_count: int
    created_at: datetime
    items: list[ItemRead]


class BestaetigenRequest(BaseModel):
    # Optionale Uebersteuerung der KI-Vorschlag-Pflicht. Wenn None,
    # wird die vorgeschlagene Pflicht uebernommen.
    pflicht_id: str | None = Field(default=None, max_length=120)


def _to_item_read(item: ImportItem) -> ItemRead:
    return ItemRead(
        id=item.id,
        dateiname=item.dateiname,
        vorgeschlagene_pflicht_id=item.vorgeschlagene_pflicht_id,
        confidence=item.confidence,
        reasoning=item.reasoning,
        status=item.status,
        dokument_id=item.dokument_id,
    )


# ── Helpers ──────────────────────────────────────────────────────────────────


def _atlas_inventar(request: Request) -> list[dict]:
    """Holt den geladenen Atlas und reduziert ihn auf {id,titel,kategorie}.

    Wir verwenden ``master_pflichten`` (ohne Alias-Duplikate) — die KI soll
    sich nicht zwischen Original und Alias entscheiden muessen.
    """
    repo_obj = getattr(request.app.state, "atlas_repo", None)
    if repo_obj is None:
        return []
    out: list[dict] = []
    for p in repo_obj.master_pflichten:
        out.append({
            "id": p.id,
            "titel": getattr(p, "titel", "") or getattr(p, "title", ""),
            "kategorie": getattr(p, "kategorie", "") or "",
        })
    return out


def _zip_member_skippable(name: str) -> bool:
    """Path-Traversal-/Hidden-Schutz beim Entpacken."""
    if not name or name.endswith("/"):
        return True
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or ".." in normalized.split("/"):
        return True
    if len(normalized) >= 2 and normalized[1] == ":":
        return True
    for part in normalized.split("/"):
        if part.startswith(_ZIP_SKIP_PREFIXES):
            return True
    return False


def _extract_files(
    raw: bytes, top_content_type: str, top_filename: str,
) -> list[tuple[str, bytes, str]]:
    """Liefert eine Liste ``(dateiname, daten, content_type)``.

    Bei ZIP-Top: entpackt alle PDF/DOCX-Member (mit Path-Traversal-Schutz
    und Per-Member-Groessengrenze).
    Bei PDF/DOCX-Top: einzelnes Tuple zurueck.

    Raises ``HTTPException`` bei kaputtem ZIP oder leerem Ergebnis.
    """
    top = top_content_type.lower()
    is_zip = (
        top in {"application/zip", "application/x-zip-compressed"}
        or top_filename.lower().endswith(".zip")
    )
    if not is_zip:
        return [(top_filename, raw, top)]

    out: list[tuple[str, bytes, str]] = []
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            for info in zf.infolist():
                if len(out) >= MAX_ITEMS_PER_BATCH:
                    break
                if _zip_member_skippable(info.filename):
                    continue
                lower = info.filename.lower()
                if not any(lower.endswith(ext) for ext in _ALLOWED_INNER_EXTS):
                    continue
                if info.file_size > MAX_ZIP_MEMBER_BYTES:
                    _logger.warning(
                        "ZIP-Member %s ueberschreitet Limit (%d B) — skip",
                        info.filename, info.file_size,
                    )
                    continue
                try:
                    data = zf.read(info)
                except (zipfile.BadZipFile, RuntimeError) as exc:
                    _logger.warning(
                        "ZIP-Member %s nicht lesbar: %s", info.filename, exc,
                    )
                    continue
                ctype, _ = mimetypes.guess_type(info.filename)
                out.append(
                    (info.filename, data, ctype or "application/octet-stream"),
                )
    except zipfile.BadZipFile as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ZIP-Datei nicht lesbar: {exc}",
        ) from exc

    if not out:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "ZIP enthielt keine verarbeitbaren PDF/DOCX-Dokumente."
            ),
        )
    return out


def _reject_oversized_pdfs(items: list[tuple[str, bytes, str]]) -> None:
    """Defense-in-depth (Issue #284) gegen pypdf-DoS-CVEs.

    Wir parsen JEDES hochgeladene PDF einmalig sehr leichtgewichtig
    (nur Trailer/Pages-Tree) und lehnen Dokumente mit > ``MAX_PDF_PAGES``
    Seiten frueh ab. So vermeiden wir, dass praeparierte „Pixelbomben" tief
    in die spaeteren pypdf-Pfade (Mappe, Preview) gelangen, wo sie CPU/RAM
    eskalieren koennen.
    """
    from pypdf import PdfReader  # lokal — keine globale Importpflicht
    from pypdf.errors import PdfReadError

    for dateiname, data, ctype in items:
        # Heuristik: nur echte PDFs pruefen (DOCX hat anderen Pfad).
        is_pdf = (
            "pdf" in (ctype or "").lower()
            or dateiname.lower().endswith(".pdf")
            or data[:5] == b"%PDF-"
        )
        if not is_pdf:
            continue
        try:
            reader = PdfReader(io.BytesIO(data))
            n_pages = len(reader.pages)
        except (PdfReadError, ValueError, OSError) as exc:
            # Kaputte PDFs lassen wir hier passieren — die spaetere
            # Klassifikation/Pruefung faengt sie individuell. Wir wollen
            # NICHT den ganzen Batch killen.
            _logger.info(
                "PDF %s nicht parsebar (skip page-check): %s", dateiname, exc,
            )
            continue
        if n_pages > MAX_PDF_PAGES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"PDF '{dateiname}' hat {n_pages} Seiten — Limit liegt "
                    f"bei {MAX_PDF_PAGES}. Bitte aufteilen."
                ),
            )


def _excerpt_for_classification(data: bytes, filename: str) -> str:
    """Heuristischer Text-Auszug fuer die KI.

    Wir wollen hier KEIN PDF-Parsing in die Heisspipeline einbauen — das
    bremst den Massenupload signifikant. Stattdessen ziehen wir
    Klartext-Schnipsel aus den Roh-Bytes (sucht ASCII-Worte). Fuer den
    KI-Klassifikator reicht das in 80%+ der Faelle; gewuenscht ist die
    Klassifikation primaer ueber DATEINAME + Doc-Struktur, nicht ueber
    den Volltext.
    """
    # Erst Dateiname (kommt im Prompt extra) — Auszug ist die Sekundaer-Quelle.
    if not data:
        return ""
    # Roh-Decodierung: latin-1 ist verlustfrei fuer Bytes 0-255, wir
    # filtern danach nicht-printable Zeichen aus.
    try:
        text = data[:20_000].decode("latin-1", errors="ignore")
    except Exception:
        return ""
    printable = "".join(
        ch if ch.isprintable() or ch in "\n\t " else " "
        for ch in text
    )
    # Wortlaengen-Filter: behalte nur Tokens >= 3 Zeichen, das filtert
    # PDF-Binary-Schrott zuverlaessig heraus.
    tokens = [t for t in printable.split() if len(t) >= 3]
    return " ".join(tokens)[:dokument_classifier._MAX_EXCERPT_CHARS]


# ── Endpoints ────────────────────────────────────────────────────────────────


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload(
    request: Request,
    file: UploadFile = File(...),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Massenupload (ZIP/PDF/DOCX) -> Batch mit KI-Vorschlaegen.

    Limits
    ------
    * 100 MB pro Upload.
    * 5 Batches/h pro Org (Rate-Limit).
    * Max 200 Items pro Batch (ZIP-Bomb-Schutz).
    """
    # 1) KI-Service muss konfiguriert sein — sonst 503 (kein Stub).
    if not dokument_classifier.is_enabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Dokument-Klassifikation ist serverseitig nicht konfiguriert. "
                "Bitte ANTHROPIC_API_KEY setzen."
            ),
        )

    # 2) Rate-Limit pro Org.
    used = repo.count_batches_in_last_hour(db, org_id=ctx.org_id)
    if used >= IMPORT_RATE_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Maximale Imports pro Stunde ({IMPORT_RATE_PER_HOUR}) "
                "erreicht. Bitte spaeter erneut versuchen."
            ),
        )

    # 3) MIME-Allowlist auf Top-Level.
    top_mime = (file.content_type or "").split(";", 1)[0].strip().lower()
    top_name = file.filename or "upload.bin"
    is_allowed = (
        top_mime in _ALLOWED_TOP_MIMES
        or top_name.lower().endswith((".zip", ".pdf", ".docx"))
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Nur ZIP, PDF oder DOCX werden unterstuetzt "
                f"(erhalten: {top_mime!r})."
            ),
        )

    # 4) Chunked-Read mit harter Groessengrenze.
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"Upload zu gross — max "
                    f"{MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
                ),
            )
        chunks.append(chunk)
    raw = b"".join(chunks)
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Leerer Upload.",
        )

    # 5) Entpacken / einzelne Datei wrappen.
    extracted = _extract_files(raw, top_mime, top_name)

    # 5b) Defense-in-depth (Issue #284): PDFs mit >MAX_PDF_PAGES Seiten
    #     vor pypdf-/Mappe-Pfaden ablehnen, um DoS-Vektoren zu reduzieren.
    _reject_oversized_pdfs(extracted)

    # 6) Batch + Items anlegen — KI-Klassifikation pro Item inline.
    atlas_inventar = _atlas_inventar(request)
    batch = repo.create_batch(
        db,
        org_id=ctx.org_id,
        created_by=ctx.user.id,
        file_count=len(extracted),
    )

    classified = 0
    for dateiname, data, ctype in extracted:
        # Datei in Storage ablegen — Storage-Key wird beim Bestaetigen in
        # documents.storage_key umgehaengt.
        storage_key, _sha, size = document_storage.save(
            ctx.org_id, dateiname, data,
        )
        excerpt = _excerpt_for_classification(data, dateiname)
        try:
            result = dokument_classifier.classify(
                excerpt, dateiname, atlas_inventar,
            )
            classified += 1
            pflicht_id = result.pflicht_id
            confidence = result.confidence
            reasoning = result.reasoning
        except dokument_classifier.ClassifierUnavailable as exc:
            # Sollte durch is_enabled()-Gate oben nicht passieren — Race?
            batch.status = "fehler"
            db.flush()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except dokument_classifier.ClassifierError as exc:
            # Einzelne KI-Failures NICHT den ganzen Batch killen — das
            # Item bleibt ohne Vorschlag, der QMB muss manuell zuordnen.
            _logger.warning(
                "Klassifikation %s fehlgeschlagen: %s", dateiname, exc,
            )
            classified += 1  # zaehlt als „verarbeitet"
            pflicht_id = None
            confidence = None
            reasoning = f"KI-Fehler — bitte manuell zuordnen ({exc})"

        repo.create_item(
            db,
            batch_id=batch.id,
            dateiname=dateiname,
            storage_key=storage_key,
            content_type=ctype,
            size_bytes=size,
            vorgeschlagene_pflicht_id=pflicht_id,
            confidence=confidence,
            reasoning=reasoning,
        )

    batch.classified_count = classified
    repo.finalize_batch_status(db, batch=batch)
    db.commit()
    db.refresh(batch)

    return UploadResponse(batch_id=batch.id, file_count=batch.file_count)


@router.get("/batches/{batch_id}", response_model=BatchRead)
def get_batch(
    batch_id: int,
    ctx: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """Status + Items eines Batches (eigene Org)."""
    batch = repo.get_batch(db, batch_id=batch_id, org_id=ctx.org_id)
    if batch is None:
        # Existenzverbergend — wie der uebrige Tenant-Schutz.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import-Batch nicht gefunden.",
        )
    items = repo.list_items(db, batch_id=batch.id, org_id=ctx.org_id)
    return BatchRead(
        id=batch.id,
        status=batch.status,
        file_count=batch.file_count,
        classified_count=batch.classified_count,
        confirmed_count=batch.confirmed_count,
        created_at=batch.created_at,
        items=[_to_item_read(i) for i in items],
    )


@router.put(
    "/items/{item_id}/bestaetigen",
    response_model=ItemRead,
)
def bestaetigen(
    item_id: int,
    request: Request,
    payload: BestaetigenRequest = Body(default_factory=BestaetigenRequest),
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Bestaetigt ein Item — erzeugt den Document-Datensatz und verlinkt ihn.

    Wenn ``pflicht_id`` im Body gesetzt ist, ueberschreibt sie den KI-Vorschlag.
    Ohne Body-Pflicht uebernehmen wir die ``vorgeschlagene_pflicht_id`` —
    fehlt auch die, antwortet der Endpoint mit 422.

    Atlas-Validierung
    -----------------
    Die finale ``chosen`` pflicht_id wird gegen ``app.state.atlas_repo``
    gepruegt. Der Halluzinations-Guard im Klassifikator schuetzt nur den
    KI-Pfad — eine manuelle Uebersteuerung durch den QMB (oder ein
    manipuliertes Frontend) muss hier sauber gegen das Atlas-Inventar
    laufen, sonst koennen beliebige 120-Zeichen-Strings als pflicht_id in
    die Items-Tabelle und damit in die Dokumentenbibliothek wandern.
    """
    item = repo.get_item(db, item_id=item_id, org_id=ctx.org_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import-Item nicht gefunden.",
        )
    if item.status != "vorschlag":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Item bereits im Status '{item.status}'.",
        )

    chosen = (payload.pflicht_id or "").strip() or item.vorgeschlagene_pflicht_id
    if not chosen:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Keine Pflicht zugeordnet — bitte pflicht_id im Body angeben."
            ),
        )

    # Atlas-Existenz pruefen — verhindert Datenmuell durch manuelle
    # Uebersteuerung. Der KI-Pfad wird bereits durch den dokument_classifier-
    # Halluzinations-Guard validiert, der Override-Pfad NICHT — also hier.
    atlas_repo = getattr(request.app.state, "atlas_repo", None)
    if atlas_repo is not None:
        try:
            valid_ids = {p.id for p in atlas_repo.master_pflichten}
        except Exception:
            valid_ids = set()
        if valid_ids and chosen not in valid_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Pflicht-ID '{chosen}' existiert nicht im Atlas."
                ),
            )

    # Document-Row anlegen. doc_type aus Dateiendung heuristisch ableiten
    # (PDF/DOCX → 'sonstiges'; finer-grained type-detection ist nicht Teil
    # dieses Issues).
    doc = document_repository.create(
        db,
        org_id=ctx.org_id,
        qb_key=None,
        doc_type="sonstiges",
        title=item.dateiname,
        original_filename=item.dateiname,
        storage_key=item.storage_key or "",
        content_type=item.content_type or "application/octet-stream",
        size_bytes=item.size_bytes,
        sha256="",  # Re-Hash spaeter, beim regulaeren Upload-Flow gepflegt
        valid_from=None,
        valid_until=None,
        uploaded_by_user_id=ctx.user.id,
        slot_key=None,
        status="entwurf",
    )

    item.status = "bestaetigt"
    item.dokument_id = doc.id
    # Falls der QMB die Pflicht uebersteuert hat, das im Item festhalten.
    item.vorgeschlagene_pflicht_id = chosen

    # Batch-Counter inkrementieren.
    batch = item.batch_id
    batch_row = repo.get_batch(db, batch_id=item.batch_id, org_id=ctx.org_id)
    if batch_row is not None:
        batch_row.confirmed_count = (batch_row.confirmed_count or 0) + 1
    db.commit()
    db.refresh(item)
    return _to_item_read(item)


@router.delete(
    "/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT,
)
def ablehnen(
    item_id: int,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
    db: Session = Depends(get_db),
):
    """Lehnt ein Item ab — Storage-Blob wird best-effort geloescht."""
    item = repo.get_item(db, item_id=item_id, org_id=ctx.org_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import-Item nicht gefunden.",
        )
    if item.status == "bestaetigt":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Item ist bereits bestaetigt — bitte das erzeugte Dokument "
                "regulaer loeschen."
            ),
        )
    if item.storage_key:
        try:
            document_storage.delete(item.storage_key)
        except Exception as exc:
            _logger.warning(
                "Storage-Delete fuer %s fehlgeschlagen: %s",
                item.storage_key, exc,
            )
    item.status = "abgelehnt"
    item.storage_key = None
    db.commit()
    return None
