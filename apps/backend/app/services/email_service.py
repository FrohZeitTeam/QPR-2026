"""E-Mail-Versand (SMTP, stdlib).

send_email() ist robust: ist SMTP nicht konfiguriert (settings.email_enabled
False), wird nur geloggt und False zurückgegeben — niemals eine Exception in
den Request geworfen. Versand-Fehler werden geloggt, nicht propagiert.

Prod nutzt Google Workspace (smtp.gmail.com:587 + App-Passwort).
"""

from __future__ import annotations

import logging
import smtplib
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
    except Exception as exc:  # noqa: BLE001 — Versand darf den Flow nie abbrechen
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
    <strong style="font-size:18px">QPR-2026</strong>
    <div style="font-size:12px;color:#a1c3df">Qualitätsprüfungs-Tool</div>
  </div>
  <div style="border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px;padding:20px;font-size:14px;line-height:1.6">
    {body}
  </div>
  <p style="font-size:11px;color:#888;margin-top:12px">
    Diese E-Mail wurde automatisch von QPR-2026 versendet. Bei Fragen wenden Sie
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
        f"<p>für Ihr QPR-2026-Konto wurde ein Passwort-Reset angefordert. "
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
        subject="QPR-2026 — Passwort zurücksetzen",
        html=_WRAP.format(body=body),
    )


def send_lifecycle(*, to: str, subject: str, body_html: str, unsubscribe_url: str) -> bool:
    """Lifecycle-/Funnel-Mail mit Abmelde-Fuß + List-Unsubscribe-Header (DSGVO)."""
    footer = (
        f"<p style='font-size:11px;color:#999;margin-top:14px'>"
        f"Sie erhalten diese Hinweise zu Ihrem QPR-2026-Konto. "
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
        subject=f"QPR-2026 — {n} Dokument{'e' if n != 1 else ''} zur Wiedervorlage ({org_name})",
        html=_WRAP.format(body=body),
    )


def send_member_invite(*, to: str, name: str, org_name: str, inviter_name: str,
                       login_url: str, reset_url: str) -> bool:
    body = (
        f"<p>Hallo {name},</p>"
        f"<p>{inviter_name} hat Sie zu <strong>{org_name}</strong> bei QPR-2026 hinzugefügt.</p>"
        f"<p>Ihr Zugang lautet auf diese E-Mail-Adresse. Vergeben Sie zunächst Ihr "
        f"persönliches Passwort:</p>"
        f"<p style='margin:18px 0'>{_button(reset_url, 'Passwort festlegen')}</p>"
        f"<p style='font-size:13px'>Danach melden Sie sich hier an: "
        f"<a href='{login_url}'>{login_url}</a></p>"
    )
    return send_email(
        to=to,
        subject=f"QPR-2026 — Einladung zu {org_name}",
        html=_WRAP.format(body=body),
    )
