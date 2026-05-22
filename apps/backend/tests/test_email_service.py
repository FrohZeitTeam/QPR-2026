"""Tests für den SMTP-E-Mail-Service (ohne echten Versand)."""

from app.core.settings import settings
from app.services import email_service


def test_send_email_disabled_returns_false(monkeypatch):
    """Ohne SMTP-Konfiguration: kein Versand, kein Crash, False."""
    monkeypatch.setattr(settings, "smtp_host", "", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "", raising=False)
    assert email_service.send_email(to="x@example.com", subject="s", html="<p>h</p>") is False


def test_send_email_uses_smtp_when_configured(monkeypatch):
    """Mit Konfiguration: smtplib wird mit STARTTLS + Login aufgerufen."""
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_port", 587, raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "secret", raising=False)
    monkeypatch.setattr(settings, "smtp_starttls", True, raising=False)

    calls = {"starttls": 0, "login": None, "sent": None}

    class FakeSMTP:
        def __init__(self, host, port, timeout=0):
            calls["host"] = host
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def ehlo(self):
            pass
        def starttls(self):
            calls["starttls"] += 1
        def login(self, user, pw):
            calls["login"] = (user, pw)
        def send_message(self, msg):
            calls["sent"] = (msg["To"], msg["Subject"])

    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)

    ok = email_service.send_email(to="dest@example.com", subject="Hallo", html="<p>Hi</p>")
    assert ok is True
    assert calls["starttls"] == 1
    assert calls["login"] == ("info@example.com", "secret")
    assert calls["sent"] == ("dest@example.com", "Hallo")


def test_send_email_swallows_errors(monkeypatch):
    """Versand-Fehler werden geschluckt (False), nicht propagiert."""
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "secret", raising=False)

    def boom(*a, **k):
        raise OSError("connection refused")

    monkeypatch.setattr(email_service.smtplib, "SMTP", boom)
    assert email_service.send_email(to="x@example.com", subject="s", html="<p>h</p>") is False


def test_reset_template_contains_link(monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_user", "info@example.com", raising=False)
    monkeypatch.setattr(settings, "smtp_password", "secret", raising=False)
    captured = {}

    class FakeSMTP:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def ehlo(self): pass
        def starttls(self): pass
        def login(self, *a): pass
        def send_message(self, msg):
            captured["html"] = msg.get_body(("html",)).get_content()

    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)
    email_service.send_password_reset(
        to="u@example.com", name="Max",
        reset_url="https://qpr.froehlichdienste.de/reset-password?token=ABC",
        expires_minutes=30,
    )
    assert "token=ABC" in captured["html"]
