"""Routine-/Digest-Service (P5).

Generalisiertes Cron-+E-Mail-Digest-Fundament mit vier Alltags-Jobs:
  A  weekly_overview        Montags-Überblick (cockpit_service.today_overview + Wächter)
  B  training_guard         Wöchentlicher Fortbildungs-/Pflichtschulungs-Wächter
  C1 event_routine_weekly   Maßnahmen-Reminder (wöchentlich, wie Cockpit)
  C2 event_routine_monthly  Ereignis-Auswertung Vormonat (monatlich)

Muster: identisch zu funnel_service.run_funnel / expiry_reminder_service.run_expiry.
Idempotenz über digest_log (UNIQUE org+kind+period_key).
SMTP-neutral: ohne SMTP wird nur geloggt, der digest_log trotzdem geschrieben.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from collections.abc import Callable

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.models.digest import DigestLog, DigestSubscription
from app.models.event import Event, EventAction
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.organization import Organization
from app.models.staff_member import StaffMember
from app.models.user import User
from app.services import audit_service, cockpit_service, email_service

logger = logging.getLogger("app.digest")

# Optionaler Sentry-Hook: nur melden, wenn das SDK initialisiert ist.
try:  # pragma: no cover - reine Import-Resilienz
    import sentry_sdk  # type: ignore
except Exception:
    sentry_sdk = None  # type: ignore


def _report_org_error(org_id: int, scope: str, exc: BaseException) -> None:
    """Pro-Org-Fehler protokollieren — kaputte Org darf den Lauf nicht killen."""
    logger.exception(
        "%s_failed", scope, extra={"org_id": org_id, "error": str(exc)}
    )
    if sentry_sdk is not None:
        try:  # pragma: no cover - reine Telemetrie
            sentry_sdk.capture_exception(exc)
        except Exception:
            pass

# ─── Schwellwerte (fachlich kommentiert) ──────────────────────────────────────

# Jahres-Pflichtfortbildung Betreuungskräfte (§ 53b SGB XI):
# 16 UE je Kalenderjahr — fachlich noch zu schärfen, konservativer Default.
_BETREUUNG_JAHRES_UE: int = 16

# Warnung bei ablaufenden Zusatzqualifikationen (Fenster wie expiry_reminder)
_QUALI_WARN_DAYS: int = 42

# Pflichtbelehrungsthemen (Substring-Match): nur eindeutige, konservative Auswahl.
_PFLICHTBELEHRUNG_THEMEN: list[str] = ["hygiene", "datenschutz", "brandschutz"]
_PFLICHTBELEHRUNG_FENSTER_TAGE: int = 365


# ─── Datenklassen ──────────────────────────────────────────────────────────────

@dataclass
class DigestRow:
    """Eine Zeile / ein Treffer im Digest."""
    category: str   # 'dokument' | 'massnahme' | 'fortbildung' | 'ereignis' | ...
    text: str       # Menschenlesbare Beschreibung
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class DigestPayload:
    kind: str
    period_key: str
    rows: list[DigestRow]

    @property
    def item_count(self) -> int:
        return len(self.rows)


@dataclass
class DigestJob:
    kind: str
    due: Callable[[date, DigestSubscription | None], bool]
    period: Callable[[date], str]
    build: Callable[[Session, Organization, date], DigestPayload]
    send_empty: bool  # True nur für weekly_overview


# ─── Hilfsfunktionen ──────────────────────────────────────────────────────────

def _period_week(today: date) -> str:
    """ISO-Woche als 'YYYY-Www'."""
    y, w, _ = today.isocalendar()
    return f"{y}-W{w:02d}"


def _period_month(today: date) -> str:
    """Aktueller Monat als 'YYYY-MM' (für Monats-Job: Vormonat)."""
    # Der Monats-Job läuft am 1. und wertet den Vormonat aus.
    first = today.replace(day=1)
    last_month = first - timedelta(days=1)
    return last_month.strftime("%Y-%m")


def _active_members(db: Session, org_id: int) -> list[StaffMember]:
    return (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active.is_(True),
            StaffMember.deleted_at.is_(None),
        )
        .all()
    )


def recipients_for(db: Session, org_id: int, roles: list[str]) -> list[str]:
    """Empfänger für gegebene Rollen: aktive, nicht-gelöschte Nutzer mit E-Mail."""
    users = (
        db.query(User)
        .filter(
            User.org_id == org_id,
            User.role.in_(roles),
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .all()
    )
    result = [u.email for u in users if u.email]
    # Fallback: falls keine Empfänger → Inhaber
    if not result and "inhaber" not in roles:
        return recipients_for(db, org_id, ["inhaber"])
    return result


def _subscription(db: Session, org_id: int, kind: str) -> DigestSubscription | None:
    return (
        db.query(DigestSubscription)
        .filter(
            DigestSubscription.org_id == org_id,
            DigestSubscription.digest_kind == kind,
        )
        .first()
    )


def _already_sent(db: Session, org_id: int, kind: str, period_key: str) -> bool:
    return (
        db.query(DigestLog)
        .filter(
            DigestLog.org_id == org_id,
            DigestLog.digest_kind == kind,
            DigestLog.period_key == period_key,
        )
        .first()
    ) is not None


def _mark_sent(
    db: Session,
    org_id: int,
    kind: str,
    period_key: str,
    recipients: list[str],
    item_count: int,
    delivered: bool,
) -> None:
    """Schreibt digest_log + audit_service.log. Bei IntegrityError (Race) ignorieren."""
    entry = DigestLog(
        org_id=org_id,
        digest_kind=kind,
        period_key=period_key,
        recipients=",".join(recipients),
        item_count=item_count,
        delivered=delivered,
        sent_at=datetime.utcnow(),
    )
    try:
        db.add(entry)
        db.flush()
        audit_service.log(
            db,
            user_id=None,
            action="digest.sent",
            org_id=org_id,
            payload={
                "kind": kind,
                "period_key": period_key,
                "item_count": item_count,
                "delivered": delivered,
            },
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.debug("digest_already_marked", extra={"org_id": org_id, "kind": kind, "period_key": period_key})


# ─── Job A: Wöchentlicher QM-Überblick ────────────────────────────────────────

def _build_weekly_overview(db: Session, org: Organization, today: date) -> DigestPayload:
    """Ruft cockpit_service.today_overview auf und reichert mit Wächter-Zeilen an."""
    now = datetime.combine(today, datetime.min.time())
    overview = cockpit_service.today_overview(db, org.id, now=now)

    rows: list[DigestRow] = []

    for d in overview.get("dokumente", []):
        if d["kind"] == "abgelaufen":
            text = f"Dokument abgelaufen: {d['title']} (seit {abs(d['tage_bis'])} Tagen)"
        else:
            text = f"Dokument bald fällig: {d['title']} (in {d['tage_bis']} Tagen)"
        rows.append(DigestRow(category="dokument", text=text, extra=d))

    for m in overview.get("massnahmen", []):
        if m["kind"] == "ueberfaellig":
            text = (
                f"Maßnahme überfällig: {m['action_text']} "
                f"(Ereignis: {m['event_title']}, seit {abs(m['tage_bis'])} Tagen)"
            )
        else:
            text = (
                f"Maßnahme fällig: {m['action_text']} "
                f"(Ereignis: {m['event_title']}, in {m['tage_bis']} Tagen)"
            )
        # Wirksamkeits-Hinweis wenn result_text fehlt (Job C1-Logik im Overview integriert)
        action = db.get(EventAction, m["id"])
        if action and not action.result_text and m["kind"] == "ueberfaellig":
            text += " — Wirksamkeitsprüfung ausstehend"
        rows.append(DigestRow(category="massnahme", text=text, extra=m))

    # Fortbildungs- und Ereignis-Zeilen von Co-Jobs anhängen, wenn diese am selben Tag fällig
    training_payload = _build_training_guard(db, org, today)
    for r in training_payload.rows:
        rows.append(r)

    period_key = _period_week(today)
    return DigestPayload(kind="weekly_overview", period_key=period_key, rows=rows)


def _due_weekly(today: date, sub: DigestSubscription | None, default_weekday: int = 0) -> bool:
    """Ist heute der konfigurierte Versandtag (Default: Montag)?"""
    weekday = default_weekday
    if sub is not None and sub.weekday is not None:
        weekday = sub.weekday
    return today.weekday() == weekday


# ─── Job B: Fortbildungs-/Pflichtschulungs-Wächter ────────────────────────────

def _build_training_guard(db: Session, org: Organization, today: date) -> DigestPayload:
    """Prüft Jahres-UE-Defizit, ablaufende Qualifikationen und überfällige Belehrungen."""
    members = _active_members(db, org.id)
    rows: list[DigestRow] = []
    current_year = today.year

    # Tracker-Tabelle (mitarbeiter_weiterbildungen) als zweite Quelle —
    # per API/Schulungsflow dokumentierte Belehrungen zählen genauso wie
    # Staff-JSON-Einträge, sonst widerspricht die Digest-Mail der UI (R15-2).
    tracker_last: dict[tuple[int, str], date] = {}
    tracker_valid: dict[tuple[int, str], date] = {}
    for wb in (
        db.query(MitarbeiterWeiterbildung)
        .filter(MitarbeiterWeiterbildung.org_id == org.id)
        .all()
    ):
        key = (wb.mitarbeiter_id, wb.weiterbildungs_typ)
        if key not in tracker_last or wb.absolviert_am > tracker_last[key]:
            tracker_last[key] = wb.absolviert_am
        if key not in tracker_valid or wb.gueltig_bis > tracker_valid[key]:
            tracker_valid[key] = wb.gueltig_bis

    for m in members:
        # (a) Jahres-UE-Soll Betreuungskräfte
        if "betreuungskraft" in (m.functions or []):
            year_hours = sum(
                float(e.get("hours", 0) or 0)
                for e in (m.training_history or [])
                if _entry_in_year(e, current_year)
            )
            if year_hours < _BETREUUNG_JAHRES_UE:
                missing = _BETREUUNG_JAHRES_UE - year_hours
                rows.append(DigestRow(
                    category="fortbildung",
                    text=(
                        f"Jahres-Fortbildung: {m.full_name} braucht noch "
                        f"{missing:.0f} UE (Pflicht: {_BETREUUNG_JAHRES_UE} UE/Jahr, § 53b SGB XI)"
                    ),
                    extra={"staff_id": m.id, "rule": "jahres_ue", "missing_ue": missing},
                ))

        # (b) Ablaufende Zusatzqualifikationen (innerhalb _QUALI_WARN_DAYS)
        for q in (m.additional_qualifications or []):
            expiry_str = q.get("expiry")
            if not expiry_str:
                continue
            try:
                expiry = date.fromisoformat(str(expiry_str))
            except ValueError:
                continue
            days_left = (expiry - today).days
            if 0 <= days_left <= _QUALI_WARN_DAYS:
                rows.append(DigestRow(
                    category="fortbildung",
                    text=(
                        f"Zusatzqualifikation läuft ab: {q.get('title', '?')} "
                        f"von {m.full_name} — noch {days_left} Tage"
                    ),
                    extra={"staff_id": m.id, "rule": "quali_ablauf", "days_left": days_left},
                ))
            elif days_left < 0:
                rows.append(DigestRow(
                    category="fortbildung",
                    text=(
                        f"Zusatzqualifikation abgelaufen: {q.get('title', '?')} "
                        f"von {m.full_name} (seit {abs(days_left)} Tagen)"
                    ),
                    extra={"staff_id": m.id, "rule": "quali_ablauf", "days_left": days_left},
                ))

        # (c) Überfällige Pflichtbelehrungen (kein passender Eintrag im letzten
        # Jahr — weder im Staff-JSON noch im Weiterbildungs-Tracker)
        for thema in _PFLICHTBELEHRUNG_THEMEN:
            last = _last_training_date(m, thema)
            t_last = tracker_last.get((m.id, thema))
            if t_last is not None and (last is None or t_last > last):
                last = t_last
            # Dokumentiert-gültiger Nachweis ⇒ nicht überfällig, egal wie alt.
            gueltig = tracker_valid.get((m.id, thema))
            if gueltig is not None and gueltig >= today:
                continue
            if last is None or (today - last).days > _PFLICHTBELEHRUNG_FENSTER_TAGE:
                rows.append(DigestRow(
                    category="fortbildung",
                    text=(
                        f"Pflichtbelehrung überfällig: {thema.capitalize()} "
                        f"für {m.full_name} (kein Eintrag in den letzten 12 Monaten)"
                    ),
                    extra={"staff_id": m.id, "rule": "pflichtbelehrung", "thema": thema},
                ))

    period_key = _period_week(today)
    return DigestPayload(kind="training_guard", period_key=period_key, rows=rows)


def _entry_in_year(entry: dict, year: int) -> bool:
    d_str = entry.get("date")
    if not d_str:
        return False
    try:
        return date.fromisoformat(str(d_str)).year == year
    except ValueError:
        return False


def _last_training_date(m: StaffMember, thema_substr: str) -> date | None:
    """Letztes Training-Datum mit passendem Thema (Substring, case-insensitive)."""
    last: date | None = None
    for entry in (m.training_history or []):
        theme = (entry.get("theme") or "").lower()
        if thema_substr.lower() not in theme:
            continue
        d_str = entry.get("date")
        if not d_str:
            continue
        try:
            d = date.fromisoformat(str(d_str))
            if last is None or d > last:
                last = d
        except ValueError:
            continue
    return last


# ─── Job C1: Maßnahmen-Reminder (wöchentlich) ─────────────────────────────────

def _build_event_routine_weekly(db: Session, org: Organization, today: date) -> DigestPayload:
    """Offene/überfällige EventActions — nutzt direkt den Maßnahmen-Teil von today_overview."""
    now = datetime.combine(today, datetime.min.time())
    overview = cockpit_service.today_overview(db, org.id, now=now)
    rows: list[DigestRow] = []

    for m in overview.get("massnahmen", []):
        if m["kind"] == "ueberfaellig":
            text = (
                f"Überfällige Maßnahme: {m['action_text']} "
                f"(Ereignis: {m['event_title']}, {abs(m['tage_bis'])} Tage überfällig)"
            )
        else:
            text = (
                f"Maßnahme fällig bald: {m['action_text']} "
                f"(Ereignis: {m['event_title']}, in {m['tage_bis']} Tagen)"
            )
        action = db.get(EventAction, m["id"])
        if action and not action.result_text and m["kind"] == "ueberfaellig":
            text += " — Wirksamkeitsprüfung ausstehend"
        rows.append(DigestRow(category="massnahme", text=text, extra=m))

    period_key = _period_week(today)
    return DigestPayload(kind="event_routine_weekly", period_key=period_key, rows=rows)


# ─── Job C2: Monatliche Ereignis-Auswertung ───────────────────────────────────

def _build_event_routine_monthly(db: Session, org: Organization, today: date) -> DigestPayload:
    """Trend-/Häufungs-Sicht über Events des Vormonats + gleitend 90 Tage."""
    # Vormonats-Fenster
    first_this = today.replace(day=1)
    last_prev = first_this - timedelta(days=1)
    first_prev = last_prev.replace(day=1)

    prev_events = (
        db.query(Event)
        .filter(
            Event.org_id == org.id,
            Event.occurred_at >= datetime.combine(first_prev, datetime.min.time()),
            Event.occurred_at < datetime.combine(first_this, datetime.min.time()),
        )
        .all()
    )

    # Zählung je event_type
    counts: dict[str, int] = {}
    kritisch: list[Event] = []
    for ev in prev_events:
        counts[ev.event_type] = counts.get(ev.event_type, 0) + 1
        if ev.severity == "kritisch":
            kritisch.append(ev)

    rows: list[DigestRow] = []

    if counts:
        for etype, cnt in sorted(counts.items(), key=lambda x: -x[1]):
            rows.append(DigestRow(
                category="ereignis",
                text=f"Ereignistyp '{etype}': {cnt}x im Vormonat",
                extra={"event_type": etype, "count": cnt, "period": last_prev.strftime("%Y-%m")},
            ))

    for ev in kritisch:
        rows.append(DigestRow(
            category="eskalation",
            text=f"Kritisches Ereignis: {ev.title} ({ev.occurred_at.date()})",
            extra={"event_id": ev.id, "severity": ev.severity},
        ))

    # Gleitend 90 Tage: Sturzhäufungen
    ninety_start = today - timedelta(days=90)
    sturz_90 = (
        db.query(Event)
        .filter(
            Event.org_id == org.id,
            Event.event_type == "sturz",
            Event.occurred_at >= datetime.combine(ninety_start, datetime.min.time()),
        )
        .count()
    )
    if sturz_90 >= 3:
        rows.append(DigestRow(
            category="haeufung",
            text=f"Sturzhäufung: {sturz_90} Stürze in den letzten 90 Tagen — Analyse empfohlen",
            extra={"event_type": "sturz", "count_90d": sturz_90},
        ))

    period_key = _period_month(today)
    return DigestPayload(kind="event_routine_monthly", period_key=period_key, rows=rows)


def _due_monthly_first(today: date, sub: DigestSubscription | None) -> bool:
    """Monats-Job läuft nur am 1. des Monats."""
    return today.day == 1


# ─── Job-Registry ─────────────────────────────────────────────────────────────

JOBS: list[DigestJob] = [
    DigestJob(
        kind="weekly_overview",
        due=lambda today, sub: _due_weekly(today, sub, default_weekday=0),
        period=_period_week,
        build=_build_weekly_overview,
        send_empty=True,  # "alles grün" senden — Vertrauens-Anker
    ),
    DigestJob(
        kind="training_guard",
        due=lambda today, sub: _due_weekly(today, sub, default_weekday=0),
        period=_period_week,
        build=_build_training_guard,
        send_empty=False,
    ),
    DigestJob(
        kind="event_routine_weekly",
        due=lambda today, sub: _due_weekly(today, sub, default_weekday=0),
        period=_period_week,
        build=_build_event_routine_weekly,
        send_empty=False,
    ),
    DigestJob(
        kind="event_routine_monthly",
        due=_due_monthly_first,
        period=lambda today: _period_month(today),
        build=_build_event_routine_monthly,
        send_empty=False,
    ),
]


# ─── Versand-Dispatcher ───────────────────────────────────────────────────────

def _send_digest(
    org: Organization,
    payload: DigestPayload,
    recipients: list[str],
    unsub_url: str,
    job: DigestJob,
) -> bool:
    """Versendet einen Digest. Gibt True zurück wenn versendet (oder SMTP aus)."""
    if not recipients:
        return True  # keine Empfänger → überspringen, aber als "erledigt" zählen

    delivered = False
    if settings.email_enabled:
        if payload.kind == "weekly_overview":
            delivered = email_service.send_weekly_digest(
                to=recipients,
                org_name=org.name,
                period_key=payload.period_key,
                rows=[{"category": r.category, "text": r.text} for r in payload.rows],
                unsubscribe_url=unsub_url,
            )
        elif payload.kind == "training_guard":
            delivered = email_service.send_training_guard(
                to=recipients,
                org_name=org.name,
                period_key=payload.period_key,
                rows=[{"category": r.category, "text": r.text} for r in payload.rows],
                unsubscribe_url=unsub_url,
            )
        elif payload.kind == "event_routine_weekly":
            delivered = email_service.send_event_routine_weekly(
                to=recipients,
                org_name=org.name,
                period_key=payload.period_key,
                rows=[{"category": r.category, "text": r.text} for r in payload.rows],
                unsubscribe_url=unsub_url,
            )
        elif payload.kind == "event_routine_monthly":
            delivered = email_service.send_event_routine_monthly(
                to=recipients,
                org_name=org.name,
                period_key=payload.period_key,
                rows=[{"category": r.category, "text": r.text} for r in payload.rows],
                unsubscribe_url=unsub_url,
            )

    return delivered


# ─── Haupt-Orchestrator ───────────────────────────────────────────────────────

def run_digests(db: Session, *, now: datetime | None = None) -> dict[str, Any]:
    """Wertet alle registrierten Jobs für alle Orgs aus.

    Muster 1:1 wie funnel_service.run_funnel / expiry_reminder_service.run_expiry.
    """
    today = (now or datetime.utcnow()).date()
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""

    orgs = (
        db.query(Organization)
        .filter(
            Organization.is_active.is_(True),
            Organization.deleted_at.is_(None),
        )
        .all()
    )

    sent = 0
    skipped = 0
    logged_only = 0
    ok = 0
    errors = 0
    durations: list[float] = []

    for org in orgs:
        t0 = time.monotonic()
        try:
            for job in JOBS:
                sub = _subscription(db, org.id, job.kind)

                # 1) Abo aktiv? (fehlende Zeile = Default-an)
                if sub is not None and not sub.enabled:
                    continue

                # 2) Fällig heute?
                if not job.due(today, sub):
                    continue

                period_key = job.period(today)

                # 3) Schon versendet diese Periode?
                if _already_sent(db, org.id, job.kind, period_key):
                    skipped += 1
                    continue

                # 4) Aggregat berechnen
                try:
                    payload = job.build(db, org, today)
                except Exception as exc:
                    logger.error(
                        "digest_build_failed",
                        extra={"org_id": org.id, "kind": job.kind, "error": str(exc)},
                    )
                    continue

                # 5) Leer-Logik: send_empty=False → nur loggen, nicht senden
                if payload.item_count == 0 and not job.send_empty:
                    _mark_sent(db, org.id, job.kind, period_key, [], 0, False)
                    logged_only += 1
                    continue

                # 6) Empfänger ermitteln
                roles_csv = (sub.recipients_role if sub else "inhaber,qmb")
                roles = [r.strip() for r in roles_csv.split(",") if r.strip()]
                recipients = recipients_for(db, org.id, roles)

                if not recipients:
                    logger.warning(
                        "digest_no_recipients",
                        extra={"org_id": org.id, "kind": job.kind},
                    )
                    continue

                # 7) Unsubscribe-URL (Wiederverwendung von funnel_service-Token)
                from app.services.funnel_service import make_unsubscribe_token
                token = make_unsubscribe_token(org.id)
                unsub_url = f"{base}/api/digest/unsubscribe?token={token}&kind={job.kind}"

                # 8) Versand
                try:
                    delivered = _send_digest(org, payload, recipients, unsub_url, job)
                except Exception as exc:
                    logger.error(
                        "digest_send_failed",
                        extra={"org_id": org.id, "kind": job.kind, "error": str(exc)},
                    )
                    continue

                # 9) Idempotenz: nur markieren wenn delivered oder kein SMTP
                if delivered or not settings.email_enabled:
                    _mark_sent(
                        db,
                        org.id,
                        job.kind,
                        period_key,
                        recipients,
                        payload.item_count,
                        delivered,
                    )
                    sent += 1
                # Bei Versandfehler NICHT markieren → nächster Lauf versucht erneut
            ok += 1
        except Exception as exc:
            errors += 1
            _report_org_error(org.id, "digest", exc)
            try:
                db.rollback()
            except Exception:
                pass
        finally:
            durations.append(round(time.monotonic() - t0, 4))

    return {
        "today": today.isoformat(),
        "orgs": len(orgs),
        "sent": sent,
        "logged_only": logged_only,
        "skipped_idempotent": skipped,
        "ok": ok,
        "errors": errors,
        "durations": durations,
    }


# ─── Hilfsfunktionen für API ──────────────────────────────────────────────────

def get_or_create_subscriptions(
    db: Session, org_id: int
) -> list[DigestSubscription]:
    """Gibt alle Abonnements der Org zurück; fehlende Zeilen werden mit Defaults angelegt."""
    from app.models.digest import DIGEST_KINDS

    existing = {
        s.digest_kind: s
        for s in db.query(DigestSubscription)
        .filter(DigestSubscription.org_id == org_id)
        .all()
    }

    result = []
    for kind in sorted(DIGEST_KINDS):
        if kind in existing:
            result.append(existing[kind])
        else:
            sub = DigestSubscription(
                org_id=org_id,
                digest_kind=kind,
                enabled=True,
                weekday=None,
                recipients_role="inhaber,qmb",
            )
            db.add(sub)
            result.append(sub)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # Race: nochmal laden
        result = (
            db.query(DigestSubscription)
            .filter(DigestSubscription.org_id == org_id)
            .all()
        )

    return result


def build_preview(db: Session, org_id: int, kind: str, now: datetime | None = None) -> DigestPayload:
    """Baut den Digest-Payload für die Vorschau (kein Versand, ignoriert Idempotenz)."""
    today = (now or datetime.utcnow()).date()
    org = db.get(Organization, org_id)
    if org is None:
        raise ValueError(f"Organisation {org_id} nicht gefunden")

    job = next((j for j in JOBS if j.kind == kind), None)
    if job is None:
        raise ValueError(f"Unbekannter digest_kind: {kind}")

    return job.build(db, org, today)
