"""Pflicht-Delegation-Service (Issue #260).

Pflichten an Mitarbeitende delegieren mit Self-Service-Upload-Link.

Token-Modell
------------
* ``upload_token`` = ``uuid.uuid4().hex`` → 32 Hex-Zeichen, 128 Bit Entropie.
* Gueltigkeit 14 Tage ab ``erstellt_am`` (siehe ``DELEGATION_TOKEN_TTL_DAYS``).
* Token ist UNIQUE — wird ein bereits geloeschter/erledigter Delegations-Datensatz
  ueber den Token aufgerufen, antwortet ``resolve_by_token`` mit None.

Tenant-Isolation
----------------
* ``create_delegation`` empfaengt ``org_id`` aus ``ctx.org_id`` (NIE Body) und
  validiert: die ``mitarbeiter_id`` MUSS in derselben Org liegen — sonst 404.
* ``resolve_by_token`` ist die EINZIGE Funktion, die ohne org_id-Kontext
  arbeitet. Sie liefert die Delegation-Zeile zurueck, deren ``org_id``-Feld
  dann der Tenant-Anchor fuer den Upload-Pfad ist.
* ``confirm_upload`` darf nur fuer Delegationen der gleichen Org laufen.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.pflicht_delegation import (
    DELEGATION_TOKEN_TTL_DAYS,
    PflichtDelegation,
)
from app.models.staff_member import StaffMember

logger = logging.getLogger(__name__)


class DelegationError(RuntimeError):
    """Domain-Fehler im Delegations-Flow (zB ungueltiger Status-Uebergang)."""


@dataclass
class DelegationCreateResult:
    delegation: PflichtDelegation
    upload_link: str


def _build_upload_link(token: str) -> str:
    """Baut den Self-Service-Upload-Link.

    Faellt zurueck auf einen relativen Pfad, wenn ``frontend_base_url`` nicht
    gesetzt ist (zB lokale Tests, Dev-Env). Der Link landet in der E-Mail an
    die MA — relative Pfade sind dort zwar nicht klickbar, aber im Body wird
    der Token sichtbar (Fallback ist besser als Crash).
    """
    base = (settings.frontend_base_url or "").rstrip("/")
    if base:
        return f"{base}/upload/{token}"
    return f"/upload/{token}"


def _generate_token() -> str:
    """Generiert einen 32-Hex-Token (128 Bit Entropie)."""
    return uuid.uuid4().hex


def create_delegation(
    db: Session,
    *,
    org_id: int,
    pflicht_id: str,
    mitarbeiter_id: int,
    created_by: int | None,
) -> DelegationCreateResult:
    """Erstellt eine neue Pflicht-Delegation.

    Validierungen
    -------------
    * ``mitarbeiter_id`` MUSS aktiv (nicht soft-deleted) in derselben Org liegen
      — sonst ``DelegationError`` mit "mitarbeiter_not_found" (API mappt auf 404).
    * Token wird hier erzeugt; UNIQUE-Constraint schuetzt vor unwahrscheinlicher
      Kollision (in 14-Tage-Fenster praktisch ausgeschlossen).

    Status nach Anlage: ``offen``.
    """
    pflicht_id = (pflicht_id or "").strip()
    if not pflicht_id:
        raise DelegationError("pflicht_id_empty")

    sm = (
        db.query(StaffMember)
        .filter(
            StaffMember.id == mitarbeiter_id,
            StaffMember.org_id == org_id,
            StaffMember.deleted_at.is_(None),
        )
        .one_or_none()
    )
    if sm is None:
        raise DelegationError("mitarbeiter_not_found")

    token = _generate_token()
    row = PflichtDelegation(
        org_id=org_id,
        pflicht_id=pflicht_id,
        mitarbeiter_id=mitarbeiter_id,
        upload_token=token,
        status="offen",
        erstellt_durch=created_by,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return DelegationCreateResult(
        delegation=row, upload_link=_build_upload_link(token),
    )


def resolve_by_token(
    db: Session, token: str,
) -> Optional[PflichtDelegation]:
    """Loest einen Upload-Token zu einer Delegation auf.

    Returns
    -------
    PflichtDelegation, wenn Token existiert UND noch nicht abgelaufen
    (< 14 Tage seit erstellt_am) UND Status nicht ``bestaetigt`` ist.
    Sonst None.

    Tenant
    ------
    Der Returnwert enthaelt ``org_id`` — der Caller MUSS diese aus der Zeile
    nehmen, NIE aus dem Request.
    """
    if not token or len(token) != 32:
        return None
    # Nur a-f0-9 zulassen — verhindert SQL-Injection-Aengste und vermeidet
    # unnoetige DB-Queries auf offensichtlich invaliden Tokens.
    if not all(c in "0123456789abcdef" for c in token):
        return None

    row = (
        db.query(PflichtDelegation)
        .filter(PflichtDelegation.upload_token == token)
        .one_or_none()
    )
    if row is None:
        return None

    # Abgelaufen?
    cutoff = datetime.utcnow() - timedelta(days=DELEGATION_TOKEN_TTL_DAYS)
    if row.erstellt_am < cutoff:
        return None

    # Bereits bestaetigt -> kein erneuter Upload moeglich
    if row.status == "bestaetigt":
        return None

    return row


def mark_uploaded(
    db: Session,
    *,
    delegation: PflichtDelegation,
    dokument_id: int,
) -> PflichtDelegation:
    """Markiert eine Delegation als ``hochgeladen`` und verknuepft das Dokument.

    Wird vom PUBLIC-Upload-Endpoint genutzt, NACHDEM der Document-Eintrag in
    derselben Org persistiert wurde.
    """
    delegation.status = "hochgeladen"
    delegation.dokument_id = dokument_id
    delegation.hochgeladen_am = datetime.utcnow()
    db.commit()
    db.refresh(delegation)
    return delegation


def confirm_upload(
    db: Session,
    *,
    delegation_id: int,
    org_id: int,
    dokument_id: int,
    qmb_user_id: int,
) -> PflichtDelegation:
    """QMB bestaetigt einen Upload — Status -> ``bestaetigt``.

    Validierungen
    -------------
    * Delegation MUSS in der ``org_id`` des Aufrufers liegen.
    * Optionale neue ``dokument_id`` (falls QMB ein anderes Dokument zuordnet);
      sie wird hier strikt nicht-validiert, da der Document-Eintrag aus dem
      API-Layer (mit Tenant-Pruefung) durchgereicht wird.
    """
    row = (
        db.query(PflichtDelegation)
        .filter(
            PflichtDelegation.id == delegation_id,
            PflichtDelegation.org_id == org_id,
        )
        .one_or_none()
    )
    if row is None:
        raise DelegationError("delegation_not_found")
    if row.status == "bestaetigt":
        raise DelegationError("delegation_already_confirmed")

    row.status = "bestaetigt"
    row.dokument_id = dokument_id
    row.bestaetigt_am = datetime.utcnow()
    row.bestaetigt_durch = qmb_user_id
    db.commit()
    db.refresh(row)
    return row


def list_delegations(
    db: Session,
    *,
    org_id: int,
    status_filter: str | None = None,
) -> list[PflichtDelegation]:
    """Listet Delegationen der Org. Optional nach Status gefiltert."""
    q = db.query(PflichtDelegation).filter(
        PflichtDelegation.org_id == org_id,
    )
    if status_filter:
        q = q.filter(PflichtDelegation.status == status_filter)
    return q.order_by(
        PflichtDelegation.erstellt_am.desc(), PflichtDelegation.id.desc(),
    ).all()


def send_invite_email(
    *,
    to: str,
    mitarbeiter_name: str,
    org_name: str,
    pflicht_titel: str,
    upload_link: str,
) -> bool:
    """Versendet die Self-Service-Einladung an die MA.

    Best-effort: bei nicht konfiguriertem SMTP wird False zurueckgegeben (kein
    Crash, kein Rollback der Delegation — der QMB sieht die Delegation in
    der Liste und kann den Link manuell teilen).

    HTML-Escape
    -----------
    ``mitarbeiter_name`` kommt aus ``StaffMember.full_name``, das vom QMB
    im UI frei eingegeben wird; ``org_name`` und ``pflicht_titel`` koennen
    ebenfalls aus QMB-Eingabe stammen. Wir escapen alle drei mit
    ``html.escape()`` und ``quote=True``, damit selbst Mail-Clients, die HTML
    aktiv rendern, keinen unbeabsichtigten Markup-/XSS-Vektor sehen. Das
    ``upload_link``-Feld wird aus eigener Token-Generierung gebaut (32 Hex)
    — wir escapen trotzdem defensiv, damit das Pattern nicht in Schule macht.
    """
    from html import escape

    from app.services.email_service import _WRAP, _button, send_email

    safe_pflicht = escape(
        (pflicht_titel or "").strip() or "Pflichtnachweis", quote=True,
    )
    safe_name = escape((mitarbeiter_name or "").strip(), quote=True)
    safe_org = escape((org_name or "").strip(), quote=True)
    safe_link = escape(upload_link or "", quote=True)
    body = (
        f"<p>Hallo {safe_name},</p>"
        f"<p><strong>{safe_org}</strong> bittet Sie, einen Nachweis fuer die "
        f"folgende Pflicht hochzuladen:</p>"
        f"<p style='margin:12px 0;padding:10px 14px;background:#f4f7fa;"
        f"border-radius:6px;font-weight:600'>{safe_pflicht}</p>"
        f"<p>Bitte klicken Sie auf den folgenden Link und laden Sie das "
        f"entsprechende Dokument hoch (PDF, JPG oder PNG, max. 20 MB). "
        f"Sie brauchen <strong>kein</strong> Konto und kein Passwort:</p>"
        f"<p style='margin:18px 0'>{_button(upload_link, 'Dokument hochladen')}</p>"
        f"<p style='font-size:12px;color:#666'>Der Link ist 14 Tage gueltig. "
        f"Falls der Button nicht funktioniert, kopieren Sie diese Adresse:<br>"
        f"<span style='word-break:break-all'>{safe_link}</span></p>"
        f"<p style='font-size:12px;color:#666'>Bei Fragen wenden Sie sich "
        f"bitte direkt an die Einrichtung. Diese Nachricht wurde "
        f"automatisch durch QPR-2026 versendet.</p>"
    )
    return send_email(
        to=to,
        subject=f"QPR-2026 — Nachweis-Anfrage von {org_name}",
        html=_WRAP.format(body=body),
    )
