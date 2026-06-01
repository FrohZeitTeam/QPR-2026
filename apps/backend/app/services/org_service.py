"""Org-Service: Onboarding, Member-Management.

Alle Operationen sind org-scoped. Der erste User einer Org bekommt
automatisch die Rolle 'inhaber'.
"""

from __future__ import annotations

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    hash_password,
    hash_refresh_token,
)
from app.core.settings import settings
from app.models.user import User
from app.repositories import audit_repository
from app.repositories.organization_repository import (
    create_organization,
    get_organization_by_id,
    update_organization,
)
from app.repositories.refresh_token_repository import create_refresh_session
from app.repositories.user_repository import (
    count_org_inhaber,
    create_user,
    get_user_by_email,
    get_user_by_email_global,
    get_user_by_id,
)
from app.repositories.refresh_token_repository import revoke_all_refresh_sessions_for_user
from app.models.event import Event, EventAction
from app.models.readiness import ReadinessAnswer, ReadinessAnswerEvidence, ReadinessAssessment
from app.models.document import Document
from app.services import password_policy
from app.services import document_storage

import logging
import secrets
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def _new_family_id() -> str:
    return secrets.token_urlsafe(24)


def _device_label(device_name: str | None, user_agent: str | None) -> str | None:
    if device_name and device_name.strip():
        return device_name.strip()[:120]
    if user_agent and user_agent.strip():
        return user_agent.strip()[:120]
    return None


def _issue_session_for_user(
    db: Session,
    *,
    user: User,
    user_agent: str | None,
    ip_address: str | None,
    device_name: str | None,
) -> tuple[str, str]:
    access_token = create_access_token(user.id, user.org_id, user.role)
    refresh_token = create_refresh_token_value()
    expires_at = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    create_refresh_session(
        db,
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        family_id=_new_family_id(),
        expires_at=expires_at,
        device_label=_device_label(device_name, user_agent),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return access_token, refresh_token


def onboard_organization(
    db: Session,
    *,
    org_name: str,
    pruefteil: str,
    email: str,
    password: str | None,
    first_name: str,
    last_name: str,
    phone: str | None = None,
    ik_number: str | None = None,
    street: str | None = None,
    postal_code: str | None = None,
    city: str | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
    device_name: str | None = None,
    auth_provider: str = "password",
    google_sub: str | None = None,
) -> dict:
    """Legt eine neue Organisation und ihren ersten Inhaber an.

    Atomar: bei Email-Kollision → 409. Bei auth_provider='google' wird KEIN
    Passwort gesetzt (Login per Google-ID-Token) und die E-Mail gilt sofort als
    bestätigt (Google liefert email_verified). Sonst Passwort-Konto wie bisher.
    """
    is_google = auth_provider == "google"
    if is_google:
        password_hash = None
        verified_email_at = datetime.utcnow()
    else:
        if not password:
            raise HTTPException(status_code=422, detail="Passwort erforderlich")
        password_policy.validate(password)
        password_hash = hash_password(password)
        verified_email_at = None

    # Verhindert verwaiste „Ghost-Orgs"/Account-Squatting: eine global bereits
    # vergebene E-Mail kann keine zweite Organisation anlegen (sonst wäre der
    # neue Account per Login nie erreichbar).
    if get_user_by_email_global(db, email) is not None:
        if not is_google:
            hash_password(password)  # Timing-Equalization
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-Mail-Adresse ist bereits registriert",
        )

    try:
        trial_ends_at = datetime.utcnow() + timedelta(days=settings.trial_days)
        org = create_organization(
            db,
            name=org_name,
            pruefteil=pruefteil,
            ik_number=(ik_number.strip() or None) if ik_number else None,
            street=(street.strip() or None) if street else None,
            postal_code=(postal_code.strip() or None) if postal_code else None,
            city=(city.strip() or None) if city else None,
            trial_ends_at=trial_ends_at,
        )
        user = create_user(
            db,
            org_id=org.id,
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
            role="inhaber",
            phone=phone,
            auth_provider=auth_provider,
            google_sub=google_sub,
            verified_email_at=verified_email_at,
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-Mail bereits in dieser Organisation vergeben",
        ) from exc

    audit_repository.append(
        db,
        user_id=user.id,
        org_id=org.id,
        action="org.onboard",
        entity_type="organization",
        entity_id=org.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"org_name": org_name, "pruefteil": pruefteil},
    )

    access_token, refresh_token = _issue_session_for_user(
        db,
        user=user,
        user_agent=user_agent,
        ip_address=ip_address,
        device_name=device_name,
    )

    # Lifecycle-Funnel: Begrüßung sofort (best effort, bricht Onboarding nie ab).
    if settings.email_enabled:
        from app.services import funnel_service
        funnel_service.send_welcome(db, org, user)

    return {
        "user": user,
        "org": org,
        "access_token": access_token,
        "refresh_token": refresh_token,
    }


def invite_member(
    db: Session,
    *,
    org_id: int,
    actor: User,
    email: str,
    password: str | None,
    first_name: str,
    last_name: str,
    role: str,
    phone: str | None = None,
    background_tasks: BackgroundTasks | None = None,
) -> User:
    """Legt einen weiteren User in derselben Org an.

    Wird kein Passwort übermittelt, generiert der Server ein kryptografisch
    sicheres Zufallspasswort (24 Zeichen, URL-safe). Die eingeladene Person
    kann es über den „Passwort vergessen"-Flow zurücksetzen.

    SMTP-Versand der Einladungsmail wird — falls ``background_tasks`` übergeben
    wird — in den FastAPI-Task-Hook eingereiht (kein 15s-Block in der Response).
    Ohne Background-Tasks (z.B. interne Aufrufe) erfolgt der Versand synchron.
    """
    import secrets as _secrets
    if not password:
        # 24-Zeichen-Token erfüllt die Mindestlänge (≥10) sicher.
        password = _secrets.token_urlsafe(18)  # ~24 Zeichen nach Base64

    if role not in ("inhaber", "qmb", "pflegekraft"):
        raise HTTPException(status_code=422, detail="Ungültige Rolle")

    # Rollen-Eskalation verhindern: nur ein Inhaber darf weitere Inhaber anlegen.
    if role == "inhaber" and actor.role != "inhaber":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nur Inhaber dürfen weitere Inhaber anlegen",
        )

    password_policy.validate(password)

    existing = get_user_by_email(db, org_id, email)
    if existing is not None:
        hash_password(password)  # Timing-Equalization
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-Mail bereits in dieser Organisation vergeben",
        )

    try:
        user = create_user(
            db,
            org_id=org_id,
            email=email,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            role=role,
            phone=phone,
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-Mail bereits in dieser Organisation vergeben",
        ) from exc

    audit_repository.append(
        db,
        user_id=actor.id,
        org_id=org_id,
        action="org.member_invite",
        entity_type="user",
        entity_id=user.id,
        payload={"email": email, "role": role},
    )

    # Einladungs-Mail mit Set-Passwort-Link (best effort; bricht die Einladung
    # nie ab). Nur wenn SMTP + Frontend-URL konfiguriert sind.
    base = settings.frontend_base_url.rstrip("/")
    if settings.email_enabled and base:
        import secrets
        from datetime import datetime, timedelta

        from app.repositories.organization_repository import get_organization_by_id
        from app.repositories.password_reset_repository import create_reset_token
        from app.services.email_service import send_member_invite

        org = get_organization_by_id(db, org_id)
        token = secrets.token_urlsafe(32)
        create_reset_token(
            db, user_id=user.id, token=token,
            expires_at=datetime.utcnow() + timedelta(days=7),
        )
        mail_kwargs = dict(
            to=user.email,
            name=user.first_name or user.email,
            org_name=(org.name if org else "Ihrer Organisation"),
            inviter_name=f"{actor.first_name} {actor.last_name}".strip() or "Ein Administrator",
            login_url=f"{base}/login",
            reset_url=f"{base}/reset-password?token={token}",
        )
        if background_tasks is not None:
            # SMTP läuft asynchron — Endpoint kehrt sofort zurück.
            background_tasks.add_task(send_member_invite, **mail_kwargs)
        else:
            send_member_invite(**mail_kwargs)
    return user


def update_member_role(
    db: Session,
    *,
    org_id: int,
    actor: User,
    target_user_id: int,
    role: str,
) -> User:
    """Ändert die Rolle eines Members. Verhindert Degradierung des letzten Inhabers."""
    target = get_user_by_id(db, target_user_id)
    if target is None or target.org_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User nicht gefunden",
        )

    if target.role == "inhaber" and role != "inhaber":
        # Prüfen ob nach der Änderung noch mindestens ein aktiver inhaber übrig bleibt
        if count_org_inhaber(db, org_id) <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Kann den letzten Inhaber nicht degradieren",
            )

    old_role = target.role
    target.role = role
    db.add(target)
    db.commit()
    db.refresh(target)

    audit_repository.append(
        db,
        user_id=actor.id,
        org_id=org_id,
        action="org.member_role_update",
        entity_type="user",
        entity_id=target.id,
        payload={"old_role": old_role, "new_role": role},
    )
    return target


def deactivate_member(
    db: Session,
    *,
    org_id: int,
    actor: User,
    target_user_id: int,
) -> User:
    """Deaktiviert einen Member (soft). Schützt letzten aktiven Inhaber."""
    target = get_user_by_id(db, target_user_id)
    if target is None or target.org_id != org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User nicht gefunden",
        )

    if target.role == "inhaber" and target.is_active:
        if count_org_inhaber(db, org_id) <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Kann den letzten aktiven Inhaber nicht deaktivieren",
            )

    target.is_active = False
    target.deleted_at = datetime.utcnow()
    db.add(target)
    db.commit()
    db.refresh(target)

    audit_repository.append(
        db,
        user_id=actor.id,
        org_id=org_id,
        action="org.member_deactivate",
        entity_type="user",
        entity_id=target.id,
    )
    return target


_PURGE_CONFIRMATION = "LÖSCHEN"


def purge_organization(
    db: Session,
    *,
    org_id: int,
    actor: User,
    confirmation: str,
) -> None:
    """Löscht/anonymisiert alle Daten der Organisation (Art. 17 DSGVO / §84 SGB X).

    Dies ist der LÖSCH-Pfad — ausdrücklich abzugrenzen vom bloßen Einfrieren/
    Abo-Auslauf: Wird ein Konto nur eingefroren oder läuft das Abo aus, bleiben
    alle Dokumente revisionssicher verwahrt. HIER hingegen — bei einer echten
    Konto-Löschung — werden auch diese revisionssicher verwahrten Dokumente
    physisch und unwiderruflich gelöscht. Es gibt danach keine Wiederherstellung.

    Sicherheitsmechanismen:
    - Nur ein aktiver Inhaber kann diese Aktion auslösen.
    - Exakte Confirmation-Phrase "LÖSCHEN" erforderlich.
    - Alle Aktionen in einer Transaktion (atomar).

    Wirkung:
    - Document-Zeilen: soft-deleted (deleted_at gesetzt), storage_key bleibt für Audit.
    - Events, EventActions, ReadinessAssessments/Answers/Evidence: gelöscht.
    - Users: deaktiviert und anonymisiert (email, Namen, password_hash unbrauchbar).
    - RefreshTokens aller User: revoked.
    - Organization: is_active=False, deleted_at gesetzt.
    - Audit-Eintrag (org.delete) wird append-only geschrieben — vor dem
      physischen Löschen, damit ein Disk-Fehler den DSGVO-Nachweis nicht
      verhindert.
    - ERST DANACH werden die Dokument-Dateien best-effort physisch gelöscht.
      Schlägt das fehl, bleibt die Karteileiche (deleted_at gesetzt,
      Datei noch da) — purge_service räumt sie nach Ablauf der
      Aufbewahrungsfrist nach.
    """
    if confirmation != _PURGE_CONFIRMATION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'Bestätigung ungültig — gib exakt "{_PURGE_CONFIRMATION}" ein',
        )

    org = get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organisation nicht gefunden")

    # Idempotenz: bereits gelöschte Org -> no-op. Ein zweiter Aufruf (Doppelklick,
    # Retry nach 500) darf weder erneut anonymisieren (Idempotenzbruch) noch einen
    # zweiten Audit-Eintrag schreiben. Der DSGVO-Marker (deleted_at) ist
    # idempotenter Endzustand — wir stoppen hier sauber.
    if org.deleted_at is not None:
        return

    # ── 1) Dokumente soft-deleten (storage_keys für späteres Aufräumen merken) ─
    # WICHTIG: Hier wird NICHT mehr physisch gelöscht. Erst nach commit
    # entfernen wir die Dateien, damit ein Disk-Fehler nicht den DSGVO-
    # Löschmarker + Audit-Eintrag verhindert.
    documents = (
        db.query(Document)
        .filter(Document.org_id == org_id, Document.deleted_at.is_(None))
        .all()
    )
    storage_keys_to_purge: list[str] = []
    for doc in documents:
        doc.deleted_at = datetime.utcnow()
        if doc.storage_key:
            storage_keys_to_purge.append(doc.storage_key)

    # ── 2) Events + EventActions löschen ─────────────────────────────────────
    event_ids = [
        row[0] for row in
        db.query(Event.id).filter(Event.org_id == org_id).all()
    ]
    if event_ids:
        db.query(EventAction).filter(EventAction.event_id.in_(event_ids)).delete(
            synchronize_session=False
        )
    db.query(Event).filter(Event.org_id == org_id).delete(synchronize_session=False)

    # ── 3) Readiness: Evidence → Answers → Assessments ───────────────────────
    assessment_ids = [
        row[0] for row in
        db.query(ReadinessAssessment.id).filter(ReadinessAssessment.org_id == org_id).all()
    ]
    if assessment_ids:
        answer_ids = [
            row[0] for row in
            db.query(ReadinessAnswer.id).filter(
                ReadinessAnswer.assessment_id.in_(assessment_ids)
            ).all()
        ]
        if answer_ids:
            db.query(ReadinessAnswerEvidence).filter(
                ReadinessAnswerEvidence.answer_id.in_(answer_ids)
            ).delete(synchronize_session=False)
        db.query(ReadinessAnswer).filter(
            ReadinessAnswer.assessment_id.in_(assessment_ids)
        ).delete(synchronize_session=False)
    db.query(ReadinessAssessment).filter(
        ReadinessAssessment.org_id == org_id
    ).delete(synchronize_session=False)

    # ── 4) Users anonymisieren + Refresh-Tokens revoken ──────────────────────
    members = db.query(User).filter(User.org_id == org_id).all()
    for u in members:
        # Refresh-Tokens revoken
        revoke_all_refresh_sessions_for_user(db, u.id)
        # Personendaten anonymisieren
        u.email = f"geloescht+{u.id}@invalid"
        u.first_name = "Gelöscht"
        u.last_name = "Gelöscht"
        u.phone = None
        u.password_hash = "PURGED"
        u.is_active = False
        u.deleted_at = datetime.utcnow()

    # ── 5) Organisation deaktivieren ─────────────────────────────────────────
    org.is_active = False
    org.deleted_at = datetime.utcnow()

    # ── 6) Audit-Eintrag (org_id bleibt referenzierbar, keine Klardaten) ─────
    # audit_repository.append() committet bereits intern — damit sind ab hier
    # alle DB-Mutationen persistiert. Ein anschließender Disk-Fehler beim
    # physischen Löschen kann den DSGVO-Marker NICHT mehr zurücknehmen.
    audit_repository.append(
        db,
        user_id=actor.id,
        org_id=org_id,
        action="org.delete",
        entity_type="organization",
        entity_id=org_id,
        payload={"org_id": org_id, "documents_to_purge": len(storage_keys_to_purge)},
    )

    # Falls der Repo-Layer in Zukunft mal kein implizites commit mehr macht:
    # explizit absichern, dass alle Mutationen persistent sind, bevor wir
    # die Files anfassen.
    db.commit()

    # ── 7) Physisch löschen (best-effort, NACH DB-Commit) ────────────────────
    # Pro Datei try/except: ein einzelner I/O-Fehler darf weder die Schleife
    # abbrechen noch eine Exception nach außen werfen. Karteileichen werden
    # später durch purge_service anhand deleted_at + storage_key aufgeräumt.
    for storage_key in storage_keys_to_purge:
        try:
            document_storage.delete(storage_key)
        except Exception:
            logger.exception(
                "purge_organization: physisches Löschen fehlgeschlagen "
                "(org_id=%s, storage_key=%s) — wird durch purge_service nachgeholt",
                org_id, storage_key,
            )


def get_org(db: Session, org_id: int):
    org = get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation nicht gefunden",
        )
    return org


def patch_org(
    db: Session,
    *,
    org_id: int,
    actor: User,
    **fields,
):
    org = get_org(db, org_id)
    # Collect only the fields that were explicitly provided (non-None)
    update_fields = {k: v for k, v in fields.items() if v is not None}
    changed_field_names = list(update_fields.keys())
    org = update_organization(db, org, **update_fields)
    audit_repository.append(
        db,
        user_id=actor.id,
        org_id=org_id,
        action="org.update",
        entity_type="organization",
        entity_id=org.id,
        payload={"fields": changed_field_names},
    )
    return org
