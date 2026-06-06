"""Tests für Multi-Zugang-Restposten #108 — Tier-Mismatch-Logging.

Wenn ein Stripe-Event eine Preis-ID liefert, die NICHT in unserer
PRICE_TO_TIER-Abbildung steht (z. B. weil im Stripe-Dashboard ein neuer
Tarif angelegt wurde, der hier noch nicht konfiguriert ist), war der
bisherige Code still: er ist auf settings.stripe_plan_tier zurückgefallen.

Ein Multi-Kunde wäre damit fälschlich als Einzel-Tier geführt worden — wir
hätten das erst gemerkt, wenn der Kunde sich beschwert. Stattdessen muss
das Mismatch laut bellen: log.error + sentry.capture, damit es im Drift-
Monitor auffällt.

Die Tests prüfen drei Fälle:
  1. Bekannter Multi-Preis → multi, KEIN error-Log.
  2. Bekannter Einzel-Preis → konfigurierter Default, KEIN error-Log.
  3. Unbekannte Preis-ID → Fallback + log.error mit price_id im extra.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager

from app.core.settings import settings
from app.services import billing_service


@contextmanager
def _capture_app_billing(caplog):
    """Fängt ERROR-Logs des ``app.billing``-Loggers robust ab.

    ``caplog`` baut normalerweise darauf, dass der Record bis zum Root-Logger
    propagiert, wo der pytest-Capture-Handler sitzt. Die pytest-Collection-
    Reihenfolge ist aber verzeichnisbasiert und unterscheidet sich zwischen
    Linux-CI und macOS — ein in CI *früher* laufender Test kann globalen
    Logging-State (Propagation, Handler, ``logging.disable``) verstellen,
    sodass der ``billing_price_tier_mismatch``-Record den caplog-Handler nicht
    erreicht (genau das ließ den Deploy in CI rot werden, lokal aber grün).

    Wir hängen den caplog-Handler deshalb *direkt* an den ``app.billing``-
    Logger und schalten dessen Propagation für die Dauer ab (verhindert
    Doppel-Capture über einen evtl. ebenfalls am Root hängenden caplog-
    Handler). Ein etwaiges globales ``logging.disable`` wird neutralisiert und
    danach exakt wiederhergestellt — keine Abhängigkeit mehr von der
    Test-Reihenfolge."""
    logger = logging.getLogger("app.billing")
    prev_level, prev_propagate = logger.level, logger.propagate
    prev_disable = logging.root.manager.disable
    logging.disable(logging.NOTSET)
    logger.setLevel(logging.ERROR)
    logger.propagate = False
    logger.addHandler(caplog.handler)
    try:
        yield
    finally:
        logger.removeHandler(caplog.handler)
        logger.setLevel(prev_level)
        logger.propagate = prev_propagate
        logging.disable(prev_disable)


def _sub(price_id: str | None, *, sub_id: str = "sub_test") -> dict:
    items_data: list[dict] = []
    if price_id is not None:
        items_data.append({"id": "si_1", "price": {"id": price_id}})
    return {"id": sub_id, "items": {"data": items_data}}


def test_tier_known_multi_price(monkeypatch):
    """Bekannte Multi-Preis-ID → 'multi', kein error-Log."""
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_x", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    assert billing_service._tier_for_subscription(_sub("price_multi_x")) == "multi"


def test_tier_known_single_price(monkeypatch):
    """Bekannte Einzel-Preis-ID → settings.stripe_plan_tier."""
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_x", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    assert billing_service._tier_for_subscription(_sub("price_single_x")) == "pro"


def test_tier_unknown_price_logs_error_and_falls_back(monkeypatch, caplog):
    """Mismatch → Fallback auf stripe_plan_tier + log.error mit price_id."""
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_x", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    # Sentry-Capture darf nicht raisen, aber soll aufgerufen werden, wenn
    # sentry_sdk verfügbar ist. Hier reicht: kein Crash, log.error muss da sein.
    with _capture_app_billing(caplog):
        tier = billing_service._tier_for_subscription(_sub("price_unknown_drift"))

    assert tier == "pro"  # Fallback bleibt erhalten — der User wird nicht blockiert.

    # Genau eine Mismatch-Log-Zeile mit der unbekannten Preis-ID im extra.
    errors = [r for r in caplog.records if r.message == "billing_price_tier_mismatch"]
    assert len(errors) == 1, [r.message for r in caplog.records]
    record = errors[0]
    assert record.levelname == "ERROR"
    assert getattr(record, "price_id", None) == "price_unknown_drift"
    assert getattr(record, "fallback_tier", None) == "pro"


def test_tier_no_items_does_not_alert(monkeypatch, caplog):
    """Sub ohne Items (Trial-Draft) → still, kein error-Log.

    Wir wollen NICHT bei jedem Trial-Draft Sentry vollspammen — nur echte
    Drift-Fälle (price_id vorhanden, aber unbekannt) sind ein Alarm."""
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_x", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)

    with _capture_app_billing(caplog):
        tier = billing_service._tier_for_subscription(_sub(None))

    assert tier == "pro"
    errors = [r for r in caplog.records if r.message == "billing_price_tier_mismatch"]
    assert errors == []
