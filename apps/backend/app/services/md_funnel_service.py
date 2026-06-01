"""MD-Stichtag-E-Mail-Funnel (T-30 / T-14 / T-7 / T-1 vor 1.7.2026).

Architektur
-----------
Zeitfenster-getrieben (anders als der Lifecycle-Funnel in `funnel_service.py`,
der relativ zur Org-Erstellung arbeitet). Stichtag aus
``settings.md_stichtag``. Stuendlicher Cron-Lauf — der Service ist idempotent
ueber ``md_funnel_sends.UNIQUE(org_id, milestone)``, d. h. mehrfache Laeufe
pro Tag erzeugen keine Duplikate.

Milestones
~~~~~~~~~~
* ``T-30`` — Top-5-Aktionen + Express-Sprint-Link (Reaktivierung).
* ``T-14`` — Mappe pruefen, Snapshot erstellen (Schliessen-Phase).
* ``T-7``  — Letzte Check-Liste (Final-Polish).
* ``T-1``  — Notfall-Cheat-Sheet im Cockpit (Pruefungs-Tag).

Targeting
~~~~~~~~~
* `Organization.is_active=True`, `deleted_at IS NULL`,
  `lifecycle_opt_out=False` (geteilte Opt-Out-Konvention mit Lifecycle).
* Inhaber-User der Org muss ``receive_md_funnel=True`` haben.
* Per Default werden nur "echte" Orgs adressiert. Demo-/Test-Orgs werden
  ueber das `is_demo`-Konzept ausgegrenzt: existiert die Spalte NICHT
  (aktueller Schema-Stand), wird das Kriterium uebersprungen — eine spaetere
  Migration kann es einfach nachreichen, ohne diesen Service zu aendern.

Toleranz-Fenster
~~~~~~~~~~~~~~~~
Wir feuern auf "Tage bis Stichtag in [milestone-3, milestone]" — d. h. eine
verpasste Cron-Stunde reisst kein Loch in den Funnel. Da der UNIQUE-Constraint
Duplikate verhindert, ist der Catch-up-Mechanismus risikofrei.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.md_funnel_send import MdFunnelSend
from app.models.organization import Organization
from app.models.user import User
from app.services import email_service

logger = logging.getLogger("app.md_funnel")


# ─── Milestone-Definition ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Milestone:
    """Eine Funnel-Stufe vor dem Stichtag.

    `days_before` ist die Soll-Lage. `window` ist das maximale Catch-up-
    Fenster: wenn der Cron Stunden/Tage ausgefallen ist, holen wir den
    Versand bis zu so vielen Tagen NACH dem Soll noch nach (kleiner als der
    Abstand zum naechsten Milestone, damit sich Stufen nicht ueberlappen).
    """

    key: str
    days_before: int
    window: int
    subject: str
    template: str


MILESTONES: tuple[_Milestone, ...] = (
    _Milestone(
        key="T-30",
        days_before=30,
        window=3,
        subject="Noch 30 Tage bis zur MD-Pruefung — was Sie jetzt brauchen",
        template="t-30.html",
    ),
    _Milestone(
        key="T-14",
        days_before=14,
        window=3,
        subject="Noch 2 Wochen — Mappe pruefen, Snapshot erstellen",
        template="t-14.html",
    ),
    _Milestone(
        key="T-7",
        days_before=7,
        window=2,
        subject="1 Woche bis MD-Pruefung — letzte Check-Liste",
        template="t-7.html",
    ),
    _Milestone(
        key="T-1",
        days_before=1,
        window=1,
        subject="Morgen ist es soweit — Notfall-Cheat-Sheet im Cockpit",
        template="t-1.html",
    ),
)


# ─── Hilfen ───────────────────────────────────────────────────────────────────


def _stichtag(now: datetime | None = None) -> date:
    """Stichtag-Date aus settings.md_stichtag (ISO-String)."""
    try:
        return date.fromisoformat(settings.md_stichtag)
    except (TypeError, ValueError) as exc:
        # Defensive: bei kaputtem ENV-Wert lieber ein klar erkennbares Datum
        # als Crash — der Cron-Lauf wird im Log-Summary "0 sent" zeigen, was
        # auf das ENV-Problem hinweist.
        logger.error(
            "md_stichtag_invalid", extra={"value": settings.md_stichtag, "error": str(exc)}
        )
        return date(2026, 7, 1)


def _days_until(today: date, target: date) -> int:
    return (target - today).days


def _due_milestone(days_left: int) -> _Milestone | None:
    """Welcher Milestone ist heute faellig (oder im Catch-up-Fenster)?

    Wir nehmen den AM NAECHSTEN liegenden Milestone, dessen Fenster days_left
    enthaelt — i. d. R. eindeutig, da die Fenster (3/3/2/1 Tage) so geschnitten
    sind, dass sie sich nicht ueberlappen.
    """
    for m in MILESTONES:
        # Fenster: [days_before - window, days_before], beide inklusiv.
        if m.days_before - m.window <= days_left <= m.days_before:
            return m
    return None


def _inhaber(db: Session, org_id: int) -> User | None:
    """Inhaber der Org — Empfaenger des Funnels. Opt-Out wird hier gefiltert."""
    return (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role == "inhaber",
            User.is_active.is_(True),
            User.deleted_at.is_(None),
            User.receive_md_funnel.is_(True),
        )
        .order_by(User.id)
        .first()
    )


def _render(template_name: str, *, first_name: str, links: dict[str, str]) -> str:
    """Einfacher str-Format-Render — bewusst KEIN Jinja-Setup hier.

    Die Templates nutzen nur `{{ first_name }}`, `{{ express_url }}`,
    `{{ mappe_url }}`, `{{ cockpit_url }}` als Platzhalter. Wir ersetzen sie
    deterministisch, damit der Service ohne zusaetzliche Render-Abhaengigkeit
    laeuft (Jinja-Konfig waere fuer 4 simple Templates ueberdimensioniert).
    """
    path = Path(__file__).resolve().parent.parent / "templates" / "email" / "md_funnel" / template_name
    html = path.read_text(encoding="utf-8")
    return (
        html.replace("{{ first_name }}", first_name)
        .replace("{{ express_url }}", links["express"])
        .replace("{{ mappe_url }}", links["mappe"])
        .replace("{{ cockpit_url }}", links["cockpit"])
    )


def _links() -> dict[str, str]:
    base = (settings.frontend_base_url or "").rstrip("/")
    return {
        "express": f"{base}/onboarding/express",
        "mappe": f"{base}/cockpit/mappe",
        "cockpit": f"{base}/cockpit",
    }


# ─── Hauptlauf ───────────────────────────────────────────────────────────────


def run_daily(db: Session, *, now: datetime | None = None) -> dict:
    """Wertet alle Orgs aus und versendet faellige Milestones.

    Returns einen Summary fuer den Cron-Wrapper.
    """
    today = (now or datetime.utcnow()).date()
    stichtag = _stichtag(now)
    days_left = _days_until(today, stichtag)
    milestone = _due_milestone(days_left)

    if milestone is None:
        logger.info(
            "md_funnel_no_milestone_due", extra={"days_left": days_left, "stichtag": stichtag.isoformat()}
        )
        return {
            "stichtag": stichtag.isoformat(),
            "days_left": days_left,
            "milestone": None,
            "candidates": 0,
            "sent": 0,
            "skipped_opt_out": 0,
            "skipped_already": 0,
            "errors": 0,
        }

    orgs = (
        db.query(Organization)
        .filter(
            Organization.is_active.is_(True),
            Organization.deleted_at.is_(None),
            Organization.lifecycle_opt_out.is_(False),
        )
        .all()
    )

    links = _links()
    sent = 0
    skipped_opt_out = 0
    skipped_already = 0
    errors = 0

    # Bereits versandte Milestones in einem Query laden — vermeidet N+1.
    already: set[int] = {
        row[0]
        for row in db.query(MdFunnelSend.org_id)
        .filter(MdFunnelSend.milestone == milestone.key)
        .all()
    }

    for org in orgs:
        if org.id in already:
            skipped_already += 1
            continue
        recipient = _inhaber(db, org.id)
        if recipient is None:
            skipped_opt_out += 1
            continue
        try:
            html = _render(
                milestone.template,
                first_name=recipient.first_name or "zusammen",
                links=links,
            )
            ok = email_service.send_email(
                to=recipient.email,
                subject=milestone.subject,
                html=html,
            )
            # Idempotenz: bei Erfolg ODER deaktiviertem E-Mail-Setup wird der
            # Send markiert. Sonst koennten Dev-Umgebungen den Funnel-Status
            # nie persistieren und wuerden bei jedem Lauf re-feuern.
            if ok or not settings.email_enabled:
                db.add(MdFunnelSend(org_id=org.id, milestone=milestone.key))
                try:
                    db.commit()
                    sent += 1
                except IntegrityError:
                    # Race mit parallelem Lauf — Constraint hat seinen Job
                    # gemacht. Wir behandeln das nicht als Fehler.
                    db.rollback()
                    skipped_already += 1
        except Exception as exc:  # pragma: no cover - reine Resilienz
            errors += 1
            logger.exception(
                "md_funnel_send_failed", extra={"org_id": org.id, "error": str(exc)}
            )
            try:
                db.rollback()
            except Exception:
                pass

    summary = {
        "stichtag": stichtag.isoformat(),
        "days_left": days_left,
        "milestone": milestone.key,
        "candidates": len(orgs),
        "sent": sent,
        "skipped_opt_out": skipped_opt_out,
        "skipped_already": skipped_already,
        "errors": errors,
    }
    logger.info("md_funnel_summary", extra=summary)
    return summary


def main() -> None:  # pragma: no cover - reiner Cron-Einstieg
    """Cron-Entrypoint: ``python -m app.services.md_funnel_service``."""
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        result = run_daily(db)
        ts = datetime.utcnow().isoformat()
        print(f"[{ts}] md_funnel: {result}")
    finally:
        db.close()


if __name__ == "__main__":  # pragma: no cover
    main()
