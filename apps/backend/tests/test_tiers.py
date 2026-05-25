"""Tests Phase 5: Pricing/Tier-Modell und Capabilities."""

from app.core import tiers


def test_normalize_tier():
    assert tiers.normalize_tier("pro") == "pro"
    assert tiers.normalize_tier("basis") == "basis"
    assert tiers.normalize_tier("integration") == "integration"
    assert tiers.normalize_tier("pilot") == "trial"
    assert tiers.normalize_tier("demo") == "trial"
    assert tiers.normalize_tier("trial") == "trial"
    assert tiers.normalize_tier(None) == "free"
    assert tiers.normalize_tier("irgendwas") == "free"


def test_capability_progression():
    free = set(tiers.capabilities_for("free"))
    basis = set(tiers.capabilities_for("basis"))
    pro = set(tiers.capabilities_for("pro"))
    integ = set(tiers.capabilities_for("integration"))
    # monoton wachsend
    assert free < basis < pro < integ
    assert tiers.CAP_DIAGNOSE in free
    assert tiers.CAP_MAPPE in basis and tiers.CAP_MAPPE not in free
    assert tiers.CAP_GENERATOR in pro and tiers.CAP_GENERATOR not in basis
    assert tiers.CAP_INTEGRATION in integ and tiers.CAP_INTEGRATION not in pro


def test_trial_sees_pro_preview():
    caps = set(tiers.capabilities_for("pilot"))
    assert tiers.CAP_GENERATOR in caps
    assert tiers.CAP_DUAL_USE in caps
    assert tiers.CAP_INTEGRATION not in caps  # Integration ist kein Trial-Vorschau-Feature


def test_has_capability():
    assert tiers.has_capability("pro", tiers.CAP_WORD_EXPORT) is True
    assert tiers.has_capability("basis", tiers.CAP_WORD_EXPORT) is False


def test_org_response_exposes_tier(client, onboarded_org):
    org = client.get("/api/org").json()
    assert org["tier"] == "trial"  # pilot-Default → Trial-Vorschau
    assert "tier_label" in org
    assert tiers.CAP_GENERATOR in org["capabilities"]


def test_trial_is_14_days(client):
    import time
    email = f"trial14_{int(time.time())}@test.de"
    client.post("/api/org/onboard", json={
        "org_name": "Trial14 GmbH", "pruefteil": "1a", "email": email,
        "password": "TestPass123!", "first_name": "T", "last_name": "14",
        "agb_accepted": True, "avv_accepted": True,
    })
    org = client.get("/api/org").json()
    assert org["trial_days_left"] >= 13  # 14 Tage minus Epsilon
