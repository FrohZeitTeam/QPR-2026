"""Dokument-Upload-Handling und Metadaten-Verwaltung."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.document import Document
from app.repositories import document_repository
from app.services import audit_service
from app.services import document_storage

# Erlaubte MIME-Typen (Whitelist)
ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        # Word
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
        # Excel
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
        # Plaintext
        "text/plain",
        # CSV (Bestandssystem-Export / Import-Mapping, Phase 4)
        "text/csv",
        "application/csv",
    }
)


# Dateinamen-Heuristik → Slot-Vorschlag (Reihenfolge = Priorität, erstes Match gewinnt)
_FILENAME_SLOT_HINTS: list[tuple[tuple[str, ...], str]] = [
    (("hygieneplan", "hygiene-plan", "hygiene"), "qb5.hygieneplan"),
    (("desinfekt", "reinigungsplan"), "qb5.desinfektionsplan"),
    (("qm-handbuch", "qm_handbuch", "qmhandbuch", "qualitaetsmanagement"), "qb5.qm_handbuch"),
    (("datenschutzkonzept", "datenschutz"), "qb5.datenschutzkonzept"),
    (("gewaltschutz", "gewalt"), "qb4.gewaltschutzkonzept"),
    (("fortbildungsplan",), "qb5.fortbildungsplan"),
    (("fortbildungsnachweis", "teilnehmerliste", "schulungsnachweis"), "qb5.fortbildungsnachweise"),
    (("notfallplan", "notfall"), "qb5.notfallplan"),
    (("organigramm",), "qb5.organigramm"),
    (("stellenbeschreibung",), "qb5.stellenbeschreibung"),
    (("qualifikationsmatrix", "qualifikation"), "qb5.qualifikationsmatrix"),
    (("dienstplan", "tourenplan", "tour"), "qb5.dienst_tourenplan"),
    (("beschwerde",), "qb5.beschwerdemanagement"),
    (("risikomanagement",), "qb5.risikomanagement_konzept"),
    (("cirs",), "qb5.cirs"),
    (("einarbeitung",), "qb5.einarbeitungskonzept"),
    (("aufnahmebogen", "aufnahme", "stammdaten"), "qb1.aufnahmebogen"),
    (("stammblatt", "notfalldatenblatt"), "qb1.stammblatt"),
    (("einwilligung", "schweigepflicht"), "qb1.einwilligung"),
    (("anamnese", "biographie", "biografie"), "qb1.anamnese"),
    (("risikoassessment", "sturzrisiko", "dekubitus", "braden"), "qb1.risikoassessment"),
    (("sturzprotokoll", "sturz"), "qb1.sturzprotokoll"),
    (("leistungsvertrag", "pflegevertrag", "vertrag"), "qb2.leistungsvertrag"),
    (("leistungsnachweis",), "qb2.leistungsnachweis"),
    (("pflegeplan", "betreuungsplan", "pflegeplanung"), "qb2.pflegeplanung"),
    (("medikamentenplan", "medikation"), "qb3.medikamentenplan"),
    (("wunddoku", "wunde"), "qb3.wunddokumentation"),
    (("schmerzprotokoll", "schmerz"), "qb3.schmerzprotokoll"),
    (("vitalwert", "blutzucker", "vitalzeichen"), "qb3.vitalwertprotokoll"),
    (("fem", "fixierung", "freiheitsentzieh"), "qb4.fem_dokumentation"),
    (("meldeprotokoll", "verdacht"), "qb4.meldeprotokoll_gewalt"),
    (("angehoerigen", "angehörigen"), "qb4.angehoerigen_protokoll"),
]


def guess_slot_for_filename(filename: str):
    """Schlägt anhand des Dateinamens einen Mappen-Slot vor (oder None)."""
    from app.services import mappe_slots

    name = (filename or "").lower()
    for keywords, slot_key in _FILENAME_SLOT_HINTS:
        if any(k in name for k in keywords):
            return mappe_slots.get_slot(slot_key)
    return None


def _check_quota(db: Session, org_id: int, new_size: int) -> None:
    """Prüft Per-Org-Quota. Wirft 413 bei Überschreitung."""
    count = document_repository.count_active(db, org_id)
    if count >= settings.max_documents_per_org:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Speicher-/Dokumentlimit der Organisation erreicht",
        )
    current_bytes = document_repository.sum_size_bytes(db, org_id)
    if current_bytes + new_size > settings.max_storage_bytes_per_org:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Speicher-/Dokumentlimit der Organisation erreicht",
        )


def upload_document(
    db: Session,
    *,
    org_id: int,
    uploaded_by_user_id: int,
    filename: str,
    content_type: str,
    data: bytes,
    title: str,
    doc_type: str,
    qb_key: str | None = None,
    valid_from: date | None = None,
    valid_until: date | None = None,
    slot_key: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    # Content-Type-Whitelist prüfen
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Dateityp '{content_type}' nicht erlaubt. "
                f"Erlaubt: {', '.join(sorted(ALLOWED_CONTENT_TYPES))}"
            ),
        )

    # Chunked-Upload-Schutz: nach dem Einlesen tatsächliche Größe prüfen
    # (Content-Length fehlt bei Transfer-Encoding: chunked).
    max_upload = settings.max_upload_bytes
    if len(data) > max_upload:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Datei zu groß — maximal {max_upload // (1024 * 1024)} MB erlaubt.",
        )

    # Per-Org-Quota prüfen (vor dem Speichern)
    _check_quota(db, org_id, new_size=len(data))

    # Datei speichern; sha256/size kommen aus storage
    storage_key, sha256, size_bytes = document_storage.save(org_id, filename, data)

    doc = document_repository.create(
        db,
        org_id=org_id,
        qb_key=qb_key,
        doc_type=doc_type,
        title=title,
        original_filename=filename,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        valid_from=valid_from,
        valid_until=valid_until,
        uploaded_by_user_id=uploaded_by_user_id,
        slot_key=slot_key,
        # Phase 2: Uploads starten als Entwurf und müssen freigegeben werden
        # (Status-Workflow). Sie zählen erst nach Freigabe in der Mappen-Coverage.
        status="entwurf",
    )

    audit_service.log(
        db,
        user_id=uploaded_by_user_id,
        org_id=org_id,
        action="document.upload",
        entity_type="document",
        entity_id=doc.id,
        ip_address=ip_address,
        user_agent=user_agent,
        # Kein Originaldateiname ins (append-only) Audit-Log — kann Patientennamen
        # enthalten und wäre dann unlöschbar. Nur unkritische Metadaten.
        payload={"doc_id": doc.id, "doc_type": doc_type, "qb_key": qb_key},
    )

    return doc


def delete_document(
    db: Session,
    *,
    org_id: int,
    doc_id: int,
    actor_user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Soft-Delete eines Dokuments; 404 wenn nicht gefunden oder falscher Tenant.

    Entfernt die physische Datei aus dem Storage (Art. 17 DSGVO / §84 SGB X) —
    die Metadaten-Zeile bleibt mit deleted_at als Nachweis erhalten.
    """
    doc = document_repository.soft_delete(db, org_id, doc_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dokument nicht gefunden",
        )

    # Dateiinhalt physisch löschen (best-effort).
    document_storage.delete(doc.storage_key)

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="document.delete",
        entity_type="document",
        entity_id=doc_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


_UNSET = object()  # Sentinel für "Feld nicht übergeben"


def update_document(
    db: Session,
    *,
    org_id: int,
    doc_id: int,
    actor_user_id: int,
    fields: dict,  # nur explizit gesetzte Felder aus der PATCH-Payload
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    doc = document_repository.update_metadata(
        db,
        org_id,
        doc_id,
        **fields,
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dokument nicht gefunden",
        )

    audit_service.log(
        db,
        user_id=actor_user_id,
        org_id=org_id,
        action="document.update",
        entity_type="document",
        entity_id=doc_id,
        ip_address=ip_address,
        user_agent=user_agent,
        # Nur Feldnamen, keine Werte (title kann Patientennamen enthalten).
        payload={"changed_fields": sorted(fields.keys())},
    )

    return doc
