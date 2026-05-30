"""Mappe-Share-Service (Issue #231, gehärtet via Issue #240).

Geschäftslogik des signierten 7-Tage-Mappen-Links:
  - ``create_share()``   — neuen Share mit kryptographisch starkem Token anlegen
  - ``validate_token()`` — Public-Token gegen DB prüfen (Ablauf, Revoke, Confirm)
  - ``register_download()`` — Download-Zähler + Zeitstempel hochziehen
  - ``revoke()`` — Share vorzeitig widerrufen
  - ``list_shares_for_org()`` — Auflistung mit Status für die UI

Issue #240 (Hansen R13-4): drei Sicherheitsschichten gegen Tippfehler-Leaks.
  - ``TRUSTED_MD_DOMAINS`` — Allowlist bekannter MD/IKK-Domains
  - ``is_trusted_recipient()`` — case-insensitiver Domain-Match
  - Two-Step-Confirm via ``confirm_share()`` für nicht-trusted Empfänger
  - Versand-Status (``email_sent_at`` / ``email_failed_at`` / ``email_error``)
    nicht mehr stumm — der Inhaber sieht jetzt, ob die Mail wirklich rausging.

Bewusst hier (nicht im Repo): die Status-Ableitung (active/expired/revoked/
downloaded/…) gehört in die fachliche Schicht, nicht in den dünnen Repo-Layer.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from typing import Callable

from sqlalchemy.orm import Session

from app.models.mappe_share import MappeShare

# Gültigkeitsdauer eines Mappen-Shares. 7 Tage decken die typische Pre-Audit-
# Woche ab — länger sollten wir Patientendaten nicht öffentlich verfügbar halten.
SHARE_TTL_DAYS: int = 7


# ─── Domain-Allowlist (Issue #240) ───────────────────────────────────────────
#
# Erfahrungsbasierte Liste der MDK/MD-Landesgesellschaften (post-Reform 2021
# heißen die meisten „Medizinischer Dienst <Bundesland>") plus IKK-Kerndomains.
# Wer nicht hier auftaucht, läuft durch den Two-Step-Confirm-Flow — das schützt
# uns vor Tippfehlern bei Inhabern, ohne die echten MD-Prüfer auszubremsen.
TRUSTED_MD_DOMAINS: frozenset[str] = frozenset(
    {
        # MD/MDK-Landesgesellschaften
        "md-bayern.de",
        "md-bund.de",
        "mdk.de",
        "mdk-baden-wuerttemberg.de",
        "mdk-bayern.de",
        "mdk-niedersachsen.de",
        "mdk-nord.de",
        "mdk-mitte.de",
        "mdk-rps.de",
        "mdk-saarland.de",
        "mdk-sachsen.de",
        "mdk-sachsen-anhalt.de",
        "mdk-thueringen.de",
        "mdk-westfalen-lippe.de",
        "mdk-nordrhein.de",
        "mdk-berlin-brandenburg.de",
        "mdk-meckpomm.de",
        # GKV-Spitzenverband (Subdomains erlaubt — siehe Match unten)
        "gkv.info",
        # Ausgewählte IKK-Domains
        "ikk-classic.de",
        "ikk-suedwest.de",
    }
)


def is_trusted_recipient(email: str | None) -> bool:
    """Prüft, ob die Empfängerdomain in der Allowlist steht.

    Match ist case-insensitiv. Subdomains zählen ebenfalls — eine Mail an
    ``prueferin.mueller@bayern.mdk-bayern.de`` ist also trusted, weil die
    Root-Domain ``mdk-bayern.de`` auf der Liste steht. Das deckt Behörden
    realistisch ab, ohne dass wir jede Außenstelle pflegen müssen.

    Leere/None-Eingaben sind explizit **nicht** trusted — bewusste Hardening-
    Default, damit ein Bug nirgendwo „leer == vertrauenswürdig" produziert.
    """
    if not email or "@" not in email:
        return False
    local, _, domain = email.rpartition("@")
    if not local or not domain:
        # ohne Local-Part (z. B. „@mdk-bayern.de") ist es keine valide
        # Adresse — wir verweigern den Trust-Match.
        return False
    domain = domain.strip().lower()
    if not domain:
        return False
    for trusted in TRUSTED_MD_DOMAINS:
        if domain == trusted or domain.endswith("." + trusted):
            return True
    return False


# ─── Erstellung + Two-Step-Confirm ───────────────────────────────────────────


def create_share(
    db: Session,
    *,
    org_id: int,
    recipient_email: str,
    created_by_user_id: int | None,
    now: datetime | None = None,
) -> MappeShare:
    """Erzeugt einen neuen Mappen-Share-Datensatz.

    Trusted-Empfänger (Domain auf Allowlist) bekommen sofort ein vollwertiges
    ``signed_token`` und können direkt downloaden. Nicht-trusted Empfänger
    bekommen erst einen ``confirm_token`` — das ``signed_token`` wird erst
    nach Klick auf den Confirm-Link generiert. So macht ein Tippfehler die
    Mappe nicht 7 Tage öffentlich, sondern führt nur zu einer „Bitte
    bestätigen Sie"-Mail an die falsche Adresse, die ignoriert oder verworfen
    werden kann.

    Token-Stärke: ``secrets.token_urlsafe(48)`` → 64 URL-sichere Zeichen,
    kryptographisch zufällig. Klartext-Speicherung ist OK, weil der Public-
    Endpoint per Lookup auflösen muss (anders als Password-Reset).
    """
    now = now or datetime.utcnow()
    email_normalized = recipient_email.strip().lower()
    trusted = is_trusted_recipient(email_normalized)

    share = MappeShare(
        org_id=org_id,
        recipient_email=email_normalized,
        # Trusted: sofort vollwertiges Download-Token. Nicht-trusted: erst nach Confirm.
        signed_token=secrets.token_urlsafe(48) if trusted else None,
        confirm_token=None if trusted else secrets.token_urlsafe(48),
        recipient_confirmed_at=now if trusted else None,
        expires_at=now + timedelta(days=SHARE_TTL_DAYS),
        download_count=0,
        created_by_user_id=created_by_user_id,
        created_at=now,
    )
    db.add(share)
    db.commit()
    db.refresh(share)
    return share


def confirm_share(
    db: Session,
    confirm_token: str,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Markiert den Share als vom Empfänger bestätigt und erzeugt das
    eigentliche Download-Token (signed_token).

    Wird **nur einmal** ausgeführt: ein zweiter Klick auf denselben Confirm-
    Link liefert denselben Share zurück, ohne das signed_token zu rotieren —
    sonst würde ein bereits verschickter Download-Link plötzlich brechen.
    """
    if not confirm_token:
        raise ValueError("Confirm-Token fehlt")
    share = db.query(MappeShare).filter(MappeShare.confirm_token == confirm_token).first()
    if share is None:
        raise ValueError("Unbekanntes Confirm-Token")
    now = now or datetime.utcnow()
    if share.expires_at < now:
        raise ShareExpiredError("Share-Link ist abgelaufen")
    if share.revoked_at is not None:
        raise ShareExpiredError("Share wurde widerrufen")
    if share.recipient_confirmed_at is None:
        share.recipient_confirmed_at = now
        share.signed_token = secrets.token_urlsafe(48)
        db.commit()
        db.refresh(share)
    return share


# ─── Token-Validierung + Download ────────────────────────────────────────────


def get_by_token(db: Session, token: str) -> MappeShare | None:
    """Reines DB-Lookup ohne Validierung — nutzen Endpoints nicht direkt."""
    if not token:
        return None
    return db.query(MappeShare).filter(MappeShare.signed_token == token).first()


def validate_token(
    db: Session,
    token: str,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Prüft Token und liefert den Share. Wirft ``ValueError`` bei ungültig
    (Endpoint übersetzt in 404), ``ShareExpiredError`` bei Ablauf/Revoke
    (Endpoint übersetzt in 410 Gone), ``ShareNotConfirmedError`` wenn das
    Token zwar existiert, aber der Empfänger den Confirm-Link noch nicht
    geklickt hat (Endpoint übersetzt in 403).
    """
    now = now or datetime.utcnow()
    share = get_by_token(db, token)
    if share is None:
        raise ValueError("Unbekanntes Share-Token")
    if share.revoked_at is not None:
        raise ShareExpiredError("Share wurde widerrufen")
    if share.expires_at < now:
        raise ShareExpiredError("Share-Link ist abgelaufen")
    if share.recipient_confirmed_at is None:
        # Defensive: signed_token sollte ohne Confirm gar nicht existieren,
        # aber wenn ein Confirm-Flow halb-fertig in der DB liegt, kein Leak.
        raise ShareNotConfirmedError(
            "Bitte zuerst Empfang bestätigen — siehe E-Mail."
        )
    return share


def register_download(
    db: Session,
    share: MappeShare,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Erhöht ``download_count`` und aktualisiert die Zeitstempel.

    Wird NACH erfolgreichem Token-Check und VOR dem Streamen des ZIPs
    aufgerufen — wenn die ZIP-Erstellung scheitert, ist der Zähler trotzdem
    hochgesetzt; das ist akzeptabel, da der Zugriff nachweislich stattfand.
    """
    now = now or datetime.utcnow()
    share.download_count = (share.download_count or 0) + 1
    share.downloaded_at_last = now
    if share.downloaded_at_first is None:
        share.downloaded_at_first = now
    db.commit()
    db.refresh(share)
    return share


def revoke(
    db: Session,
    share: MappeShare,
    *,
    now: datetime | None = None,
) -> MappeShare:
    """Sofortiges Widerrufen — der Public-Endpoint liefert ab dann 410."""
    if share.revoked_at is None:
        share.revoked_at = now or datetime.utcnow()
        db.commit()
        db.refresh(share)
    return share


def list_shares_for_org(db: Session, org_id: int) -> list[MappeShare]:
    """Alle Shares einer Org, neueste zuerst (für UI-Liste)."""
    return (
        db.query(MappeShare)
        .filter(MappeShare.org_id == org_id)
        .order_by(MappeShare.created_at.desc())
        .all()
    )


def derive_status(share: MappeShare, *, now: datetime | None = None) -> str:
    """Status für die UI ableiten:

      ``revoked`` | ``expired`` | ``pending_confirm`` |
      ``downloaded`` | ``active``

    Erst Revoke/Expiry prüfen, dann Confirm-Pending (Two-Step nicht abgeschlossen),
    dann ob bereits geöffnet wurde — sonst würde ein widerrufener, aber bereits
    einmal geöffneter Link fälschlich als „aktiv heruntergeladen" gezeigt.
    """
    now = now or datetime.utcnow()
    if share.revoked_at is not None:
        return "revoked"
    if share.expires_at < now:
        return "expired"
    if share.recipient_confirmed_at is None:
        return "pending_confirm"
    if (share.download_count or 0) > 0:
        return "downloaded"
    return "active"


# ─── Versand-Status (Issue #240) ─────────────────────────────────────────────


def send_with_status(
    db: Session,
    share: MappeShare,
    send_fn: Callable[[], object],
    *,
    now: datetime | None = None,
) -> None:
    """Wrapper für den Hintergrund-Mailversand: schreibt Erfolg bzw. Fehler
    sichtbar an den Share-Datensatz, anstatt Exceptions stumm zu schlucken.

    ``send_fn`` ist eine no-arg-Callable, die genau einen E-Mail-Versand
    auslöst (z. B. ``lambda: email_service.send_mappe_share(...)``). So
    bleibt der Service neutral gegenüber Mail-Typ (Confirm- vs. Download-
    Mail) und der Inhaber sieht in der UI „Mail versendet ✓" oder
    „Mail fehlgeschlagen — erneut".

    Hintergrund: Der BG-Task läuft außerhalb des Request-Lifecycles. Eine
    rohe Exception würde nur in den Worker-Logs landen — der Inhaber sähe
    weiterhin „active" und müsste auf eine Reklamation des MD warten. Wir
    persistieren deshalb das tatsächliche SMTP-Ergebnis.
    """
    now = now or datetime.utcnow()
    try:
        result = send_fn()
    except Exception as exc:  # noqa: BLE001 — bewusst breit, BG-Task darf nicht crashen
        share.email_failed_at = now
        # str(exc)[:500] hält das Audit-Feld kompakt; volle Stacktraces
        # gehören ins Worker-Log, nicht in eine UI-sichtbare DB-Spalte.
        share.email_error = str(exc)[:500] or exc.__class__.__name__
        share.email_sent_at = None
        db.commit()
        db.refresh(share)
        return
    # email_service.send_*() liefert bewusst False statt zu raisen, wenn SMTP
    # nicht erreichbar oder gar nicht konfiguriert ist. Wir behandeln False
    # **wie** einen Fehler in der Status-Spur — sonst sähe der Inhaber „Mail
    # versendet ✓" obwohl gar kein SMTP konfiguriert ist (Demo-Setup).
    if result is False:
        share.email_failed_at = now
        share.email_error = "SMTP nicht erreichbar oder nicht konfiguriert"
        share.email_sent_at = None
        db.commit()
        db.refresh(share)
        return
    share.email_sent_at = now
    share.email_failed_at = None
    share.email_error = None
    db.commit()
    db.refresh(share)


class ShareExpiredError(Exception):
    """Token ist abgelaufen oder widerrufen — Endpoint mappt auf 410 Gone."""


class ShareNotConfirmedError(Exception):
    """Token existiert, aber Empfänger hat Confirm-Klick noch nicht erledigt
    — Endpoint mappt auf 403 mit Hinweis auf die Confirm-Mail.
    """
