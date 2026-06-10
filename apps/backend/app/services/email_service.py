"""E-Mail-Versand (SMTP, stdlib).

send_email() ist robust: ist SMTP nicht konfiguriert (settings.email_enabled
False), wird nur geloggt und False zurückgegeben — niemals eine Exception in
den Request geworfen. Versand-Fehler werden geloggt, nicht propagiert.

Prod nutzt Google Workspace (smtp.gmail.com:587 + App-Passwort).
"""

from __future__ import annotations

import logging
import smtplib
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr

from app.core.settings import settings

logger = logging.getLogger("app.email")


def send_email(
    *, to: str, subject: str, html: str, text: str | None = None,
    extra_headers: dict[str, str] | None = None,
) -> bool:
    """Sendet eine E-Mail. Returns True bei Erfolg, sonst False (kein Raise)."""
    if not settings.email_enabled:
        logger.warning("email_skipped_not_configured", extra={"to": to, "subject": subject})
        return False

    from_addr = settings.smtp_from or settings.smtp_user
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((settings.smtp_from_name, from_addr))
    msg["To"] = to
    for k, v in (extra_headers or {}).items():
        msg[k] = v
    msg.set_content(text or _strip_html(html))
    msg.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            server.ehlo()
            if settings.smtp_starttls:
                server.starttls()
                server.ehlo()
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        logger.info("email_sent", extra={"to": to, "subject": subject})
        return True
    except Exception as exc:
        logger.error("email_send_failed", extra={"to": to, "subject": subject, "error": str(exc)})
        return False


def _strip_html(html: str) -> str:
    """Sehr simpler Fallback-Plaintext (für Clients ohne HTML)."""
    import re

    text = re.sub(r"<br\s*/?>", "\n", html)
    text = re.sub(r"</p>", "\n\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


# ─── Vorlagen ─────────────────────────────────────────────────────────────────

_WRAP = """\
<div style="font-family:Arial,Helvetica,sans-serif;max-width:560px;margin:0 auto;color:#111">
  <div style="background:#1a5276;color:#fff;padding:16px 20px;border-radius:8px 8px 0 0">
    <strong style="font-size:18px">QM-Cockpit</strong>
    <div style="font-size:12px;color:#a1c3df">Qualitätsprüfungs-Tool</div>
  </div>
  <div style="border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px;padding:20px;font-size:14px;line-height:1.6">
    {body}
  </div>
  <p style="font-size:11px;color:#888;margin-top:12px">
    Diese E-Mail wurde automatisch von QM-Cockpit versendet. Bei Fragen wenden Sie
    sich an Ihre Administration.
  </p>
</div>"""


def _button(href: str, label: str) -> str:
    return (
        f'<a href="{href}" style="display:inline-block;background:#2e86c1;color:#fff;'
        f'text-decoration:none;padding:10px 18px;border-radius:6px;font-weight:600">{label}</a>'
    )


def send_password_reset(*, to: str, name: str, reset_url: str, expires_minutes: int) -> bool:
    body = (
        f"<p>Hallo {name},</p>"
        f"<p>für Ihr QM-Cockpit-Konto wurde ein Passwort-Reset angefordert. "
        f"Klicken Sie auf den Button, um ein neues Passwort zu vergeben:</p>"
        f"<p style='margin:18px 0'>{_button(reset_url, 'Neues Passwort setzen')}</p>"
        f"<p style='font-size:12px;color:#666'>Der Link ist {expires_minutes} Minuten gültig. "
        f"Falls der Button nicht funktioniert, kopieren Sie diese Adresse:<br>"
        f"<span style='word-break:break-all'>{reset_url}</span></p>"
        f"<p style='font-size:12px;color:#666'>Haben Sie das nicht angefordert, "
        f"ignorieren Sie diese E-Mail — Ihr Passwort bleibt unverändert.</p>"
    )
    return send_email(
        to=to,
        subject="QM-Cockpit — Passwort zurücksetzen",
        html=_WRAP.format(body=body),
    )


def send_email_verification(*, to: str, name: str, verify_url: str, expires_hours: int) -> bool:
    body = (
        f"<p>Hallo {name},</p>"
        f"<p>willkommen bei QM-Cockpit. Bitte bestätigen Sie Ihre E-Mail-Adresse, "
        f"damit Sie echte Daten von Pflegebedürftigen hochladen können:</p>"
        f"<p style='margin:18px 0'>{_button(verify_url, 'E-Mail-Adresse bestätigen')}</p>"
        f"<p style='font-size:12px;color:#666'>Der Link ist {expires_hours} Stunden gültig. "
        f"Falls der Button nicht funktioniert, kopieren Sie diese Adresse:<br>"
        f"<span style='word-break:break-all'>{verify_url}</span></p>"
        f"<p style='font-size:12px;color:#666'>Ihr Zugang inkl. Testphase funktioniert auch "
        f"vorher — die Bestätigung schaltet nur den Upload echter Patientendaten frei.</p>"
    )
    return send_email(
        to=to,
        subject="QM-Cockpit — E-Mail-Adresse bestätigen",
        html=_WRAP.format(body=body),
    )


def send_lifecycle(*, to: str, subject: str, body_html: str, unsubscribe_url: str) -> bool:
    """Lifecycle-/Funnel-Mail mit Abmelde-Fuß + List-Unsubscribe-Header (DSGVO)."""
    footer = (
        f"<p style='font-size:11px;color:#999;margin-top:14px'>"
        f"Sie erhalten diese Hinweise zu Ihrem QM-Cockpit-Konto. "
        f"<a href='{unsubscribe_url}' style='color:#999'>Keine solchen E-Mails mehr erhalten</a>."
        f"</p>"
    )
    return send_email(
        to=to,
        subject=subject,
        html=_WRAP.format(body=body_html + footer),
        extra_headers={"List-Unsubscribe": f"<{unsubscribe_url}>"},
    )


def send_expiry_digest(*, to: list[str], org_name: str, items: list[dict], docs_url: str) -> bool:
    """Sammel-Reminder über bald fällige Dokumente (Wiedervorlage/Ablauf).

    items: [{"title","doc_type","window","review_date"}]. Empfänger: Inhaber/QMB.
    """
    if not to:
        return False
    rows = "".join(
        f"<tr>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee'>{i.get('title') or i.get('doc_type')}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;white-space:nowrap'>{i.get('review_date','')}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #eee;white-space:nowrap'>in {i.get('window')} Tagen</td>"
        f"</tr>"
        for i in items
    )
    body = (
        f"<p>Hallo,</p>"
        f"<p>für <strong>{org_name}</strong> stehen Dokumente zur Wiedervorlage an "
        f"(Prüf-/Ablaufdatum rückt näher):</p>"
        f"<table style='border-collapse:collapse;width:100%;font-size:13px;margin:12px 0'>"
        f"<tr style='text-align:left;color:#555'>"
        f"<th style='padding:6px 10px;border-bottom:2px solid #ddd'>Dokument</th>"
        f"<th style='padding:6px 10px;border-bottom:2px solid #ddd'>Fällig am</th>"
        f"<th style='padding:6px 10px;border-bottom:2px solid #ddd'></th></tr>"
        f"{rows}</table>"
        f"<p style='margin:18px 0'>{_button(docs_url, 'Dokumente öffnen')}</p>"
        f"<p style='font-size:12px;color:#666'>Bitte prüfen und ggf. eine neue Version freigeben, "
        f"damit Ihre Prüfungsmappe aktuell bleibt.</p>"
    )
    n = len(items)
    return send_email(
        to=", ".join(to),
        subject=f"QM-Cockpit — {n} Dokument{'e' if n != 1 else ''} zur Wiedervorlage ({org_name})",
        html=_WRAP.format(body=body),
    )


# ─── Digest-Vorlagen (P5) ─────────────────────────────────────────────────────

_DIGEST_KIND_LABELS: dict[str, str] = {
    "weekly_overview": "Wöchentlicher QM-Überblick",
    "training_guard": "Fortbildungs-Wächter",
    "event_routine_weekly": "Maßnahmen-Reminder",
    "event_routine_monthly": "Monats-Auswertung Ereignisse",
}

_CATEGORY_ICONS: dict[str, str] = {
    "dokument": "📄",
    "massnahme": "⚠️",
    "fortbildung": "🎓",
    "ereignis": "📊",
    "eskalation": "🚨",
    "haeufung": "📈",
}

# Mapping Kategorie → Frontend-Pfad. Wenn die Row im extra-Dict eine passende
# Detail-ID liefert (siehe _row_deeplink), wird daraus ein vollqualifizierter
# Deep-Link gebaut; ansonsten fällt es auf den Listen-Pfad zurück.
_CATEGORY_PATHS: dict[str, str] = {
    "dokument": "/dokumente",
    "massnahme": "/ereignisse",
    "fortbildung": "/mitarbeiter",
    "ereignis": "/ereignisse",
    "eskalation": "/ereignisse",
    "haeufung": "/ereignisse",
}


def _row_deeplink(category: str, extra: dict, base_url: str) -> str:
    """Baut einen vollqualifizierten Deep-Link zum passenden Detail-Eintrag.

    Erwartet base_url ohne trailing slash (z. B. https://qpr.froehlichdienste.de).
    Fällt auf die Listen-Seite zurück, wenn keine spezifische ID vorhanden ist.
    """
    path = _CATEGORY_PATHS.get(category, "/dashboard")
    # category-spezifische ID aus extra ziehen (siehe digest_service.DigestRow.extra)
    detail_id: int | str | None = None
    if category == "fortbildung":
        detail_id = extra.get("staff_id")
    elif category == "massnahme":
        # extra entstammt cockpit_service.today_overview → 'event_id' verlinkt das Ereignis
        detail_id = extra.get("event_id") or extra.get("id")
    elif category == "dokument":
        detail_id = extra.get("document_id") or extra.get("id")
    elif category in ("ereignis", "eskalation", "haeufung"):
        detail_id = extra.get("event_id") or extra.get("id")
    suffix = f"/{detail_id}" if detail_id not in (None, "") else ""
    return f"{base_url}{path}{suffix}"


def _digest_rows_html(rows: list[dict], base_url: str = "") -> str:
    """Baut eine HTML-Zeilenliste aus den Digest-Rows.

    Wenn ``base_url`` gesetzt ist, wird jeder Eintrag zu einem klickbaren
    Deep-Link in die Web-App (Fix für Issue #294: ``base_url`` wurde zuvor
    durchgereicht aber nie verwendet → broken / nicht-existente Links).
    """
    if not rows:
        return (
            "<p style='color:#2e7d32;font-weight:600'>✅ Alles grün — "
            "keine Handlungsbedarfe diese Woche.</p>"
        )
    base = (base_url or "").rstrip("/")
    parts: list[str] = []
    for r in rows:
        category = r.get("category", "")
        icon = _CATEGORY_ICONS.get(category, "•")
        text = r.get("text", "")
        if base:
            href = _row_deeplink(category, r.get("extra") or {}, base)
            content = (
                f"<a href='{href}' style='color:#1a5276;text-decoration:none'>{text}</a>"
            )
        else:
            content = text
        parts.append(
            f"<li style='padding:6px 0;border-bottom:1px solid #f0f0f0'>"
            f"{icon} <span style='font-size:13px;color:#333'>{content}</span>"
            f"</li>"
        )
    return f"<ul style='list-style:none;padding:0;margin:0'>{''.join(parts)}</ul>"


def _digest_footer(unsubscribe_url: str, kind: str) -> str:
    label = _DIGEST_KIND_LABELS.get(kind, kind)
    return (
        f"<p style='font-size:11px;color:#999;margin-top:14px'>"
        f"Sie erhalten diesen automatischen QM-Digest ({label}). "
        f"<a href='{unsubscribe_url}' style='color:#999'>Diesen Digest abbestellen</a>."
        f"</p>"
    )


def send_weekly_digest(
    *,
    to: list[str],
    org_name: str,
    period_key: str,
    rows: list[dict],
    unsubscribe_url: str,
) -> bool:
    """Wöchentlicher QM-Überblick (Montags-Digest)."""
    if not to:
        return False
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    n = len(rows)
    status_line = (
        "alles grün diese Woche 🟢"
        if n == 0
        else f"{n} Hinweis{'e' if n != 1 else ''} diese Woche"
    )
    body = (
        f"<p>Hallo,</p>"
        f"<p>hier ist der wöchentliche QM-Überblick für <strong>{org_name}</strong> "
        f"({period_key}): <strong>{status_line}</strong></p>"
        f"<div style='margin:16px 0'>{_digest_rows_html(rows, base)}</div>"
    )
    if base:
        body += f"<p style='margin:16px 0'>{_button(f'{base}/dashboard', 'Zum Dashboard')}</p>"
    body += _digest_footer(unsubscribe_url, "weekly_overview")

    return send_email(
        to=", ".join(to),
        subject=f"QM-Cockpit — QM-Überblick {period_key} ({org_name})",
        html=_WRAP.format(body=body),
        extra_headers={"List-Unsubscribe": f"<{unsubscribe_url}>"},
    )


def send_training_guard(
    *,
    to: list[str],
    org_name: str,
    period_key: str,
    rows: list[dict],
    unsubscribe_url: str,
) -> bool:
    """Fortbildungs-/Pflichtschulungs-Wächter."""
    if not to or not rows:
        return False
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    n = len(rows)
    body = (
        f"<p>Hallo,</p>"
        f"<p>Der Fortbildungs-Wächter für <strong>{org_name}</strong> meldet "
        f"<strong>{n} Hinweis{'e' if n != 1 else ''}</strong>:</p>"
        f"<div style='margin:16px 0'>{_digest_rows_html(rows, base)}</div>"
    )
    if base:
        body += f"<p style='margin:16px 0'>{_button(f'{base}/mitarbeiter', 'Mitarbeiterstamm öffnen')}</p>"
    body += _digest_footer(unsubscribe_url, "training_guard")

    return send_email(
        to=", ".join(to),
        subject=f"QM-Cockpit — Fortbildungs-Wächter {period_key} ({org_name})",
        html=_WRAP.format(body=body),
        extra_headers={"List-Unsubscribe": f"<{unsubscribe_url}>"},
    )


def send_event_routine_weekly(
    *,
    to: list[str],
    org_name: str,
    period_key: str,
    rows: list[dict],
    unsubscribe_url: str,
) -> bool:
    """Maßnahmen-Reminder (wöchentlich)."""
    if not to or not rows:
        return False
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    n = len(rows)
    body = (
        f"<p>Hallo,</p>"
        f"<p>Für <strong>{org_name}</strong> liegen <strong>{n} offene Maßnahme"
        f"{'n' if n != 1 else ''}</strong> vor:</p>"
        f"<div style='margin:16px 0'>{_digest_rows_html(rows, base)}</div>"
    )
    if base:
        body += f"<p style='margin:16px 0'>{_button(f'{base}/ereignisse', 'Ereignisse öffnen')}</p>"
    body += _digest_footer(unsubscribe_url, "event_routine_weekly")

    return send_email(
        to=", ".join(to),
        subject=f"QM-Cockpit — Maßnahmen-Reminder {period_key} ({org_name})",
        html=_WRAP.format(body=body),
        extra_headers={"List-Unsubscribe": f"<{unsubscribe_url}>"},
    )


def send_event_routine_monthly(
    *,
    to: list[str],
    org_name: str,
    period_key: str,
    rows: list[dict],
    unsubscribe_url: str,
) -> bool:
    """Monatliche Ereignis-Auswertung."""
    if not to or not rows:
        return False
    base = settings.frontend_base_url.rstrip("/") if settings.frontend_base_url else ""
    n = len(rows)
    body = (
        f"<p>Hallo,</p>"
        f"<p>Die monatliche Ereignis-Auswertung für <strong>{org_name}</strong> "
        f"(Vormonat {period_key}) liegt vor — <strong>{n} Eintrag"
        f"{'räge' if n != 1 else ''}</strong>:</p>"
        f"<div style='margin:16px 0'>{_digest_rows_html(rows, base)}</div>"
        f"<p style='font-size:12px;color:#555;margin-top:12px'>"
        f"Für eine ausführliche Dokumentation können Sie über die "
        f"<a href='{base}/dokumente'>Dokumentengenerierung</a> einen "
        f"CIRS-Meldebogen oder Maßnahmen-Evaluierungsbogen erstellen.</p>"
    )
    if base:
        body += f"<p style='margin:16px 0'>{_button(f'{base}/ereignisse', 'Ereignisse öffnen')}</p>"
    body += _digest_footer(unsubscribe_url, "event_routine_monthly")

    return send_email(
        to=", ".join(to),
        subject=f"QM-Cockpit — Ereignis-Auswertung {period_key} ({org_name})",
        html=_WRAP.format(body=body),
        extra_headers={"List-Unsubscribe": f"<{unsubscribe_url}>"},
    )


def send_mappe_share_confirm(
    *,
    to: str,
    org_name: str,
    confirm_url: str,
    expires_at: datetime,
    sender_name: str | None = None,
) -> bool:
    """Two-Step-Confirm-Mail an nicht-trusted Empfänger (Issue #240).

    Bewusst kein Download-Link! Wir senden nur eine Bestätigungs-Aufforderung:
    Klick auf „Empfang bestätigen" generiert erst das eigentliche Download-Token
    und versendet dann die finale Mappe-Mail. So führt ein Tippfehler des
    Inhabers (falsche MD-Domain) nicht zu einer 7 Tage öffentlich
    erreichbaren Patientenmappe, sondern nur zu einer ignorierten Confirm-Mail.
    """
    sender_line = f" (im Auftrag von {sender_name})" if sender_name else ""
    expires_str = expires_at.strftime("%d.%m.%Y, %H:%M")
    body = (
        f"<p>Guten Tag,</p>"
        f"<p>die Einrichtung <strong>{org_name}</strong>{sender_line} möchte Ihnen "
        f"die aktuelle Prüfungsmappe (QPR 2026) über QM-Cockpit zukommen lassen.</p>"
        f"<p>Damit wir Patientendaten ausschließlich an den vorgesehenen Empfänger "
        f"weiterreichen, bestätigen Sie bitte zuerst, dass Sie der berechtigte "
        f"MD-Prüfer/die berechtigte MD-Prüferin sind. Erst nach Ihrer Bestätigung "
        f"erhalten Sie eine zweite Mail mit dem eigentlichen Download-Link.</p>"
        f"<p style='margin:18px 0'>{_button(confirm_url, 'Empfang bestätigen')}</p>"
        f"<p style='font-size:12px;color:#666'>"
        f"Diese Anfrage ist bis <strong>{expires_str}</strong> gültig. Falls Sie "
        f"nicht der vorgesehene Empfänger sind, ignorieren Sie diese E-Mail bitte "
        f"einfach — die Patientendaten werden dann <strong>nicht</strong> versendet.</p>"
        f"<p style='font-size:12px;color:#666'>Falls der Button nicht funktioniert, "
        f"kopieren Sie diese Adresse:<br>"
        f"<span style='word-break:break-all'>{confirm_url}</span></p>"
    )
    return send_email(
        to=to,
        subject=f"QM-Cockpit — Empfangsbestätigung für Prüfungsmappe von {org_name}",
        html=_WRAP.format(body=body),
    )


def send_mappe_share(
    *,
    to: str,
    org_name: str,
    download_url: str,
    expires_at: datetime,
    sender_name: str | None = None,
) -> bool:
    """Mappen-Link an den MD (Issue #231).

    Bewusst sachlich: der MD-Prüfer bekommt einen Einzeiler + Button + Hinweis
    auf Gültigkeit + Hinweis dass der Link nur einmal-bzw-mehrfach geöffnet
    werden kann. Keine Marketing-Phrasen — das ist ein Behörden-Touchpoint.
    """
    sender_line = f" von {sender_name}" if sender_name else ""
    expires_str = expires_at.strftime("%d.%m.%Y, %H:%M")
    body = (
        f"<p>Guten Tag,</p>"
        f"<p>im Auftrag der Einrichtung <strong>{org_name}</strong> erhalten Sie{sender_line}"
        f" anbei den Zugriff auf die aktuelle Prüfungsmappe (QPR 2026) als ZIP-Archiv:</p>"
        f"<p style='margin:18px 0'>{_button(download_url, 'Mappe herunterladen')}</p>"
        f"<p style='font-size:12px;color:#666'>"
        f"Der Link ist bis <strong>{expires_str}</strong> gültig und kann mehrfach genutzt werden. "
        f"Falls der Button nicht funktioniert, kopieren Sie diese Adresse:<br>"
        f"<span style='word-break:break-all'>{download_url}</span></p>"
        f"<p style='font-size:12px;color:#666'>Bei Fragen zur Mappe wenden Sie sich bitte direkt "
        f"an die Einrichtung. Diese Nachricht wurde automatisch durch QM-Cockpit "
        f"versendet (Sozialdatenschutz: nur autorisierte Empfänger).</p>"
    )
    return send_email(
        to=to,
        subject=f"QM-Cockpit — Prüfungsmappe von {org_name}",
        html=_WRAP.format(body=body),
    )


def send_member_invite(*, to: str, name: str, org_name: str, inviter_name: str,
                       login_url: str, reset_url: str) -> bool:
    body = (
        f"<p>Hallo {name},</p>"
        f"<p>{inviter_name} hat Sie zu <strong>{org_name}</strong> bei QM-Cockpit hinzugefügt.</p>"
        f"<p>Ihr Zugang lautet auf diese E-Mail-Adresse. Vergeben Sie zunächst Ihr "
        f"persönliches Passwort:</p>"
        f"<p style='margin:18px 0'>{_button(reset_url, 'Passwort festlegen')}</p>"
        f"<p style='font-size:13px'>Danach melden Sie sich hier an: "
        f"<a href='{login_url}'>{login_url}</a></p>"
    )
    return send_email(
        to=to,
        subject=f"QM-Cockpit — Einladung zu {org_name}",
        html=_WRAP.format(body=body),
    )
