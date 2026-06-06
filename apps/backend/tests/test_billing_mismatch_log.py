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

HINWEIS zum Log-Assert (Fälle 3/4): Wir prüfen NICHT über ``caplog`` oder einen
eigenen Logging-Handler, sondern bespitzeln ``billing_service.logger.error``
direkt per ``mock.patch.object``. Grund: ``caplog`` hängt an der Root-
Propagation und an pytest-internem Handler-State; die pytest-Collection-
Reihenfolge ist verzeichnisbasiert und unterscheidet sich zwischen Linux-CI und
macOS, sodass ein in CI früher laufender Test den globalen Logging-State so
verstellen kann, dass das Capture leer bleibt (das ließ den Deploy wiederholt
rot werden, lokal aber grün, und ließ sich auf macOS nicht reproduzieren). Der
Mock auf die Logger-Methode ist von alledem unabhängig — er prüft direkt, OB und
WOMIT ``logger.error`` aufgerufen wurde.
"""

from __future__ import annotations

from unittest.mock import patch

from app.core.settings import settings
from app.services import billing_service

_MISMATCH = "billing_price_tier_mismatch"


def _sub(price_id: str | None, *, sub_id: str = "sub_test") -> dict:
    items_data: list[dict] = []
    if price_id is not None:
        items_data.append({"id": "si_1", "price": {"id": price_id}})
    return {"id": sub_id, "items": {"data": items_data}}


def _patch_prices(monkeypatch):
    monkeypatch.setattr(settings, "stripe_price_id_multi", "price_multi_x", raising=False)
    monkeypatch.setattr(settings, "stripe_price_id", "price_single_x", raising=False)
    monkeypatch.setattr(settings, "stripe_plan_tier", "pro", raising=False)
    # Flex-Preis hier bewusst leeren, damit "price_unknown_drift" garantiert
    # in KEINER konfigurierten Preis-ID auftaucht (sonst Pfad-A statt Mismatch).
    monkeypatch.setattr(settings, "stripe_price_id_flex", None, raising=False)


def _mismatch_calls(mock_error):
    return [c for c in mock_error.call_args_list if c.args and c.args[0] == _MISMATCH]


def test_tier_known_multi_price(monkeypatch):
    """Bekannte Multi-Preis-ID → 'multi', kein error-Log."""
    _patch_prices(monkeypatch)
    with patch.object(billing_service.logger, "error") as mock_error:
        tier = billing_service._tier_for_subscription(_sub("price_multi_x"))
    assert tier == "multi"
    assert _mismatch_calls(mock_error) == []


def test_tier_known_single_price(monkeypatch):
    """Bekannte Einzel-Preis-ID → settings.stripe_plan_tier."""
    _patch_prices(monkeypatch)
    with patch.object(billing_service.logger, "error") as mock_error:
        tier = billing_service._tier_for_subscription(_sub("price_single_x"))
    assert tier == "pro"
    assert _mismatch_calls(mock_error) == []


def test_tier_unknown_price_logs_error_and_falls_back(monkeypatch):
    """Mismatch → Fallback auf stripe_plan_tier + log.error mit price_id."""
    _patch_prices(monkeypatch)

    with patch.object(billing_service.logger, "error") as mock_error:
        tier = billing_service._tier_for_subscription(_sub("price_unknown_drift"))

    assert tier == "pro"  # Fallback bleibt erhalten — der User wird nicht blockiert.

    # Genau ein log.error("billing_price_tier_mismatch", extra={... price_id ...}).
    calls = _mismatch_calls(mock_error)
    assert len(calls) == 1, mock_error.call_args_list
    _, kwargs = calls[0]
    extra = kwargs.get("extra", {})
    assert extra.get("price_id") == "price_unknown_drift"
    assert extra.get("fallback_tier") == "pro"


def test_tier_no_items_does_not_alert(monkeypatch):
    """Sub ohne Items (Trial-Draft) → still, kein error-Log.

    Wir wollen NICHT bei jedem Trial-Draft Sentry vollspammen — nur echte
    Drift-Fälle (price_id vorhanden, aber unbekannt) sind ein Alarm."""
    _patch_prices(monkeypatch)

    with patch.object(billing_service.logger, "error") as mock_error:
        tier = billing_service._tier_for_subscription(_sub(None))

    assert tier == "pro"
    assert _mismatch_calls(mock_error) == []
