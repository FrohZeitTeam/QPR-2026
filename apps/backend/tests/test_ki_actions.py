"""Tests für ki_actions_service + GET .../gaps/{gap_id}/ai-actions (Issue #228).

Alle KI-Aufrufe werden gemockt — kein echter Anthropic-Key nötig. Geprüft wird:

  * Reine Service-Logik (Signatur, Normalisierung, Sanitizing) ohne DB/HTTP.
  * Cache-Hit: identische Lücke → kein zweiter KI-Call.
  * ENV-Fallback ohne API-Key: leere Liste + Hinweis, KEIN 5xx (graceful).
  * Anti-Halluzination: unbrauchbare KI-Antworten ⇒ leere Liste.
  * Tenant-Isolation: fremdes Assessment → 404.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.models.ki_action_suggestion import KiActionSuggestion
from app.services import ki_actions_service as kas


# ─── Reine Logik (ohne DB) ────────────────────────────────────────────────────


class TestGapSignature:
    def test_stable_for_same_inputs(self):
        a = kas._gap_signature("QB1.1.1", "C", "1a")
        b = kas._gap_signature("QB1.1.1", "C", "1a")
        assert a == b
        assert len(a) == 64  # sha256-hex

    def test_distinct_for_different_pruefteile(self):
        a = kas._gap_signature("QB1.1.1", "C", "1a")
        b = kas._gap_signature("QB1.1.1", "C", "1b")
        assert a != b

    def test_distinct_for_different_signals(self):
        a = kas._gap_signature("QB1.1.1", "C", "1a")
        b = kas._gap_signature("QB1.1.1", "offen", "1a")
        assert a != b

    def test_changes_with_facts_ctx(self):
        """Issue #241: zwei Orgs mit unterschiedlichem Profil → unterschiedliche Cache-Keys."""
        small = {"staff.count": 3, "staff.functions": ["pdl"], "leistung.aki": True}
        large = {"staff.count": 42, "staff.functions": ["pdl", "fk", "hk"], "leistung.aki": True}
        a = kas._gap_signature("QB1.1.1", "C", "1a", small)
        b = kas._gap_signature("QB1.1.1", "C", "1a", large)
        assert a != b, "facts_ctx muss die Cache-Signatur beeinflussen"

    def test_same_facts_same_signature_across_orgs(self):
        """Zwei Orgs mit gleichem Profil teilen den Cache (PII-frei generalisierbar)."""
        ctx = {
            "staff.count": 8,
            "staff.functions": ["pdl", "fk"],
            "leistung.aki": True,
            "leistung.phkp": False,
            "org.pflegesoftware": "Vivendi",
        }
        a = kas._gap_signature("QB1.1.1", "C", "1a", dict(ctx))
        b = kas._gap_signature("QB1.1.1", "C", "1a", dict(ctx))
        assert a == b


class TestFactsSignature:
    def test_stable_for_same_inputs(self):
        ctx = {
            "staff.count": 8,
            "staff.functions": ["pdl", "fk"],
            "staff.qualifications": ["AP", "EP"],
            "leistung.aki": True,
            "leistung.phkp": False,
            "org.pflegesoftware": "Vivendi",
        }
        assert kas._facts_signature(ctx) == kas._facts_signature(dict(ctx))

    def test_sort_order_does_not_matter(self):
        """Reihenfolge in Listen darf den Hash nicht ändern."""
        a = kas._facts_signature({"staff.functions": ["pdl", "fk", "hk"]})
        b = kas._facts_signature({"staff.functions": ["hk", "pdl", "fk"]})
        assert a == b

    def test_empty_ctx_yields_stable_default(self):
        a = kas._facts_signature({})
        b = kas._facts_signature({})
        assert a == b
        # Kein Crash, deterministischer String
        assert isinstance(a, str) and ":" in a

    def test_staff_count_binned_not_exact(self):
        """Personalstärke fließt nur als Bin in den Hash — exakte Zahlen werden gepoolt."""
        # 6 und 10 sind beide im Bin "6-15" → gleicher Sig-Bestandteil
        a = kas._facts_signature({"staff.count": 6})
        b = kas._facts_signature({"staff.count": 10})
        assert a == b
        # 5 (Bin "1-5") vs. 6 (Bin "6-15") → unterschiedlich
        c = kas._facts_signature({"staff.count": 5})
        assert a != c

    def test_pii_staff_names_not_in_hash(self):
        """PII-Test: Klarnamen in functions kommen nicht in den Bucket-Bin.

        Selbst wenn fälschlich Personenkennungen in staff.functions landen,
        ändert das nur den functions_hash — aber NICHT den Personalstärke-Bin.
        Der Bin bleibt also stabil über verschiedene Personenkennungen hinweg.
        """
        ctx_a = {
            "staff.count": 8,
            "staff.functions": ["pdl-anna-müller", "fk-bernd-schmidt"],
        }
        ctx_b = {
            "staff.count": 8,
            "staff.functions": ["pdl-cora-meier", "fk-dirk-weber"],
        }
        sig_a = kas._facts_signature(ctx_a)
        sig_b = kas._facts_signature(ctx_b)
        # Beide Signaturen beginnen mit demselben Personalstärke-Bin ("6-15:")
        bin_a = sig_a.split(":")[0]
        bin_b = sig_b.split(":")[0]
        assert bin_a == bin_b == "6-15"
        # Klarnamen selbst dürfen nicht im Klartext erscheinen
        for name in ("anna", "müller", "bernd", "schmidt", "cora", "meier", "dirk", "weber"):
            assert name not in sig_a.lower()
            assert name not in sig_b.lower()

    def test_pflegesoftware_normalized_lowercase(self):
        a = kas._facts_signature({"org.pflegesoftware": "Vivendi"})
        b = kas._facts_signature({"org.pflegesoftware": "VIVENDI"})
        c = kas._facts_signature({"org.pflegesoftware": "vivendi"})
        assert a == b == c

    def test_handles_invalid_types_gracefully(self):
        """Defensiv: kaputte Datentypen lassen die Signatur nicht crashen."""
        sig = kas._facts_signature(
            {
                "staff.count": "viele",  # int erwartet → 0
                "staff.functions": "pdl",  # Liste erwartet → []
                "leistung.aki": None,
            }
        )
        assert isinstance(sig, str)


class TestNormalizeAnswerSignal:
    @pytest.mark.parametrize(
        "status,typ,expected",
        [
            ("C", "ABCD", "C"),
            ("D", "ABCD", "D"),
            ("teilweise", "ABCD", "B"),
            ("offen", "ABCD", "offen"),
            (None, "ABCD", "offen"),
            ("nein", "binaer", "nein"),
            ("offen", "binaer", "offen"),
            (None, "binaer", "offen"),
        ],
    )
    def test_normalize(self, status, typ, expected):
        assert kas._normalize_answer_signal(status, typ) == expected


class TestSanitizeResponse:
    def test_filters_short_titles(self):
        raw = {
            "actions": [
                {"title": "x", "detail": "Genug Text hier um die Länge zu erfüllen.",
                 "effort_estimate": "gering"},
            ]
        }
        assert kas._sanitize_response(raw) == []

    def test_filters_short_details(self):
        raw = {
            "actions": [
                {"title": "Sinnvoller Titel", "detail": "kurz", "effort_estimate": "mittel"},
            ]
        }
        assert kas._sanitize_response(raw) == []

    def test_caps_to_max_actions(self):
        item = {
            "title": "Maßnahme XY",
            "detail": "Eine ausreichend lange Beschreibung der Maßnahme XY.",
            "effort_estimate": "gering",
        }
        raw = {"actions": [item] * 10}
        out = kas._sanitize_response(raw)
        assert len(out) == kas.MAX_ACTIONS

    def test_unknown_effort_defaults_to_mittel(self):
        raw = {
            "actions": [
                {"title": "Verfahrensanweisung erstellen",
                 "detail": "Wir formulieren eine schriftliche Verfahrensanweisung.",
                 "effort_estimate": "extrem"},
            ]
        }
        out = kas._sanitize_response(raw)
        assert out[0]["effort_estimate"] == "mittel"

    def test_handles_non_dict(self):
        assert kas._sanitize_response({"actions": "nope"}) == []
        assert kas._sanitize_response({}) == []


# ─── DB-gestützte Tests ───────────────────────────────────────────────────────


@pytest.fixture()
def seeded(db_session):
    from seed.seed_checklists import seed_from_files

    seed_from_files(db_session)
    return db_session


@pytest.fixture()
def assessment_for_org(client, seeded, onboarded_org):
    """Erzeugt ein Assessment für die eingeloggte Org und liefert (assessment_dict, item_code, item_id)."""
    r = client.post("/api/readiness/assessments", json={"title": "KI-Actions"})
    assert r.status_code == 201, r.text
    a = r.json()

    # Holt erstes Item aus aktivem Katalog
    cat = client.get("/api/catalog/active").json()
    aspect = cat["aspects"][0]
    item = aspect["items"][0]
    return a, item["item_code"], item["id"]


def _good_action() -> dict:
    return {
        "title": "Verfahrensanweisung dokumentieren",
        "detail": "Erstellen Sie eine schriftliche Verfahrensanweisung mit Verantwortlichkeiten "
        "und Prüfintervallen. Halten Sie die Schulung der Mitarbeitenden im Protokoll fest.",
        "effort_estimate": "mittel",
        "links_to_template": "verfahrensanweisung_pflege",
    }


def _fake_chat(monkeypatch, response: dict, *, configured: bool = True, calls: dict | None = None):
    """Mockt ki_service-Aufrufe. ``calls`` zählt Aufrufe (falls übergeben)."""
    counter = calls if calls is not None else {"n": 0}

    def _chat(**kwargs):
        counter["n"] = counter.get("n", 0) + 1
        return dict(response)

    monkeypatch.setattr(kas.ki_service, "is_configured", lambda: configured)
    monkeypatch.setattr(kas.ki_service, "chat_structured", _chat)
    return counter


class TestSuggestActionsForGap:
    def test_returns_actions_and_caches(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, item_code, _item_id = assessment_for_org
        calls = _fake_chat(monkeypatch, {"actions": [_good_action()]})

        first = kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert first["ki_enabled"] is True
        assert first["cached"] is False
        assert len(first["actions"]) == 1
        assert first["actions"][0]["title"] == "Verfahrensanweisung dokumentieren"

        # Cache-Zeile existiert
        assert seeded.query(KiActionSuggestion).count() == 1

        # Zweiter Aufruf: identische Lücke → Cache-Hit, KEIN neuer KI-Call.
        second = kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert second["cached"] is True
        assert second["actions"] == first["actions"]
        assert calls["n"] == 1, "KI darf bei Cache-Hit nicht erneut gerufen werden"

    def test_resolves_by_item_id_too(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, _item_code, item_id = assessment_for_org
        _fake_chat(monkeypatch, {"actions": [_good_action()]})

        out = kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=str(item_id)
        )
        assert len(out["actions"]) == 1

    def test_no_api_key_graceful_empty_with_hint(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, item_code, _ = assessment_for_org
        calls = _fake_chat(monkeypatch, {"actions": []}, configured=False)

        out = kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert out["ki_enabled"] is False
        assert out["actions"] == []
        assert out["hint"]  # Hinweis-Text vorhanden
        assert calls["n"] == 0, "Ohne KI-Key darf chat_structured nicht aufgerufen werden"

        # Es wurde KEIN Cache-Eintrag angelegt.
        assert seeded.query(KiActionSuggestion).count() == 0

    def test_empty_actions_not_cached(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        """KI liefert nur Müll/leer → leere Liste, aber NICHT cachen."""
        a, item_code, _ = assessment_for_org
        _fake_chat(monkeypatch, {"actions": [{"title": "x", "detail": "y", "effort_estimate": "mittel"}]})

        out = kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert out["actions"] == []
        assert out["hint"]
        assert seeded.query(KiActionSuggestion).count() == 0

    def test_unknown_gap_404(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, _, _ = assessment_for_org
        _fake_chat(monkeypatch, {"actions": [_good_action()]})

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            kas.suggest_actions_for_gap(
                seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id="UNBEKANNT.99"
            )
        assert exc.value.status_code == 404

    def test_unknown_assessment_404(
        self, seeded, client, onboarded_org, monkeypatch
    ):
        _fake_chat(monkeypatch, {"actions": [_good_action()]})

        from fastapi import HTTPException

        org_id = onboarded_org["org_id"] if "org_id" in onboarded_org else onboarded_org.get("active_org_id", 1)
        with pytest.raises(HTTPException) as exc:
            kas.suggest_actions_for_gap(
                seeded, org_id=org_id, assessment_id=99999, gap_id="QB1.1.1"
            )
        assert exc.value.status_code == 404

    def test_expired_cache_triggers_new_call(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        """Cache-Einträge älter als CACHE_TTL_DAYS gelten als Miss."""
        a, item_code, _ = assessment_for_org
        calls = _fake_chat(monkeypatch, {"actions": [_good_action()]})

        kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert calls["n"] == 1

        # created_at künstlich altern lassen
        row = seeded.query(KiActionSuggestion).one()
        row.created_at = datetime.utcnow() - timedelta(days=kas.CACHE_TTL_DAYS + 1)
        seeded.commit()

        kas.suggest_actions_for_gap(
            seeded, org_id=a["org_id"], assessment_id=a["id"], gap_id=item_code
        )
        assert calls["n"] == 2, "Abgelaufener Cache muss zu neuem KI-Call führen"


# ─── HTTP-Endpoint ────────────────────────────────────────────────────────────


class TestAiActionsEndpoint:
    def test_endpoint_returns_actions(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, item_code, _ = assessment_for_org
        _fake_chat(monkeypatch, {"actions": [_good_action()]})

        r = client.get(
            f"/api/readiness/assessments/{a['id']}/gaps/{item_code}/ai-actions"
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["item_code"] == item_code
        assert body["ki_enabled"] is True
        assert len(body["actions"]) == 1
        assert body["actions"][0]["effort_estimate"] in ("gering", "mittel", "hoch")

    def test_endpoint_graceful_without_ki(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, item_code, _ = assessment_for_org
        _fake_chat(monkeypatch, {"actions": []}, configured=False)

        r = client.get(
            f"/api/readiness/assessments/{a['id']}/gaps/{item_code}/ai-actions"
        )
        # KEIN 503: graceful Degradation
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ki_enabled"] is False
        assert body["actions"] == []
        assert body["hint"]

    def test_endpoint_tenant_isolation(
        self, seeded, client, onboarded_org, second_org_client, monkeypatch
    ):
        """Fremde Org darf das Assessment der eigenen Org nicht abfragen → 404."""
        _fake_chat(monkeypatch, {"actions": [_good_action()]})
        r = client.post("/api/readiness/assessments", json={"title": "A"})
        a = r.json()
        cat = client.get("/api/catalog/active").json()
        item_code = cat["aspects"][0]["items"][0]["item_code"]

        r2 = second_org_client.get(
            f"/api/readiness/assessments/{a['id']}/gaps/{item_code}/ai-actions"
        )
        assert r2.status_code == 404

    def test_endpoint_resolves_public_token(
        self, seeded, client, onboarded_org, assessment_for_org, monkeypatch
    ):
        a, item_code, _ = assessment_for_org
        _fake_chat(monkeypatch, {"actions": [_good_action()]})

        r = client.get(
            f"/api/readiness/assessments/{a['public_token']}/gaps/{item_code}/ai-actions"
        )
        assert r.status_code == 200, r.text
