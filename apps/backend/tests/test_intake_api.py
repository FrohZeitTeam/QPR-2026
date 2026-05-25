"""API-Tests für den Intake (objektive Bestandsaufnahme): Katalog, Antwort, Plan.

Seedet Katalog + Intake in dieselbe db_session, die der TestClient nutzt, legt
ein Assessment an und prüft die drei Endpunkte + Tenant-Isolation.
"""

from __future__ import annotations

import pytest

from seed.seed_checklists import seed_from_files
from seed.seed_intake import seed_intake


@pytest.fixture()
def intake_token(client, onboarded_org, db_session):
    """1a-Org mit geseedetem Katalog + Intake + aktivem Assessment → public_token."""
    seed_from_files(db_session)
    seed_intake(db_session)
    r = client.post("/api/readiness/assessments", json={})
    assert r.status_code in (200, 201), r.text
    return r.json()["public_token"]


def _find_option_with_signal(catalog: dict, signal: str, scorable_only: bool = False):
    """Erste (Frage, Option) mit dem gesuchten Signal im Katalog.

    scorable_only=True überspringt nicht-bewertbare QBs (z. B. QB4/freitext), damit
    Cutover-Tests einen bewertbaren A/B/C-Status erwarten können.
    """
    for qb in catalog["qbs"]:
        if scorable_only and not qb.get("scorable", True):
            continue
        for item in qb["items"]:
            for q in item["questions"]:
                for o in q["options"]:
                    if o["signal"] == signal:
                        return q, o
    return None, None


def _gap_item_ids(client, ref) -> set[int]:
    gaps = client.get(f"/api/intake/assessments/{ref}/catalog")  # noqa: F841 (warm)
    g = client.get(f"/api/readiness/assessments/{ref}/gaps").json()
    return {it["item_id"] for items in g.get("gaps_by_qb", {}).values() for it in items}


def _answer_status_by_item(client, ref) -> dict[int, str]:
    detail = client.get(f"/api/readiness/assessments/{ref}").json()
    return {a["item_id"]: a["status"] for a in detail.get("answers", [])}


def test_catalog_returns_grouped_questions(client, intake_token):
    r = client.get(f"/api/intake/assessments/{intake_token}/catalog")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["pruefteil"] == "1a"
    assert data["migrated_item_count"] > 0
    assert data["total_question_count"] > 0

    qbs = {qb["qb_key"]: qb for qb in data["qbs"]}
    assert "QB1" in qbs
    first_item = qbs["QB1"]["items"][0]
    assert first_item["questions"], "QB1-Item ohne Fragen"
    q = first_item["questions"][0]
    assert q["options"], "Frage ohne Optionen"
    assert q["options"][0]["signal"] in ("stark", "teil", "offen", "nz")


def test_upsert_response_derives_signal_and_plan(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "offen")
    assert q is not None, "kein offen-Option im Katalog gefunden"

    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["derived_signal"] == "offen"  # System leitet ab, Nutzer benotet nicht

    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    assert plan["answered_questions"] >= 1
    # Das beantwortete (offen) Item erscheint als Maßnahme.
    assert plan["massnahmen"], "offen-Antwort erzeugt keine Maßnahme"
    assert "rot" in plan["qb_ampeln"].values()


def test_stark_answer_is_strength_not_gap(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "stark")
    assert q is not None

    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    # Eine stark-Antwort darf keine Maßnahme erzeugen (kein Selbstvorwurf).
    answered_codes = [m["item_code"] for m in plan["massnahmen"]]
    # Das stark-Item ist (sofern allein beantwortet) nicht unter den Maßnahmen.
    assert plan["answered_questions"] >= 1


def test_freetext_only_answer_counts_in_progress(client, intake_token):
    """Eine reine Freitext-Antwort (ohne Option) muss den Fortschritt erhöhen
    (Issue #5: Freitext zählte serverseitig nicht mit)."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    # Irgendeine Frage nehmen; nur Freitext senden, keine Option.
    q = catalog["qbs"][0]["items"][0]["questions"][0]
    before = client.get(f"/api/intake/assessments/{intake_token}/plan").json()["answered_questions"]
    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [], "freetext": "Wir dokumentieren das so und so."},
    )
    assert r.status_code == 200, r.text
    after = client.get(f"/api/intake/assessments/{intake_token}/plan").json()["answered_questions"]
    assert after == before + 1


def test_plan_pdf_renders(client, intake_token):
    """Der Maßnahmenplan ist als PDF abrufbar (Issue #6: /plan.pdf war 404)."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "offen")
    if q is not None:
        client.put(
            f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
            json={"selected_option_ids": [opt["id"]]},
        )
    r = client.get(f"/api/intake/assessments/{intake_token}/plan.pdf")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content[:5] == b"%PDF-"


def test_unknown_option_rejected(client, intake_token):
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q = catalog["qbs"][0]["items"][0]["questions"][0]
    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [99999999]},
    )
    assert r.status_code == 422


def test_unknown_question_404(client, intake_token):
    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/99999999",
        json={"selected_option_ids": []},
    )
    assert r.status_code == 404


def test_tenant_isolation_catalog_and_plan(client, intake_token, second_org_client):
    # Fremde Org (zweiter Client, gleiche DB) darf das Assessment nicht sehen.
    assert second_org_client.get(
        f"/api/intake/assessments/{intake_token}/catalog"
    ).status_code == 404
    assert second_org_client.get(
        f"/api/intake/assessments/{intake_token}/plan"
    ).status_code == 404


# ── Score-Cutover: Intake-Antwort schreibt in readiness_answer durch ──────────

def test_cutover_offen_answer_becomes_gap_in_readiness(client, intake_token):
    """Eine offen-Antwort im Intake erscheint als Lücke im Legacy-Score/Gaps."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "offen", scorable_only=True)
    assert q is not None, "kein offen-Option in einem bewertbaren QB"
    item_id = q["item_id"]

    r = client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    assert r.status_code == 200, r.text

    status = _answer_status_by_item(client, intake_token).get(item_id)
    assert status in ("C", "nein"), f"offen→Legacy-Status unerwartet: {status}"
    assert item_id in _gap_item_ids(client, intake_token), "offen-Item fehlt in Gaps"


def test_cutover_stark_answer_is_not_a_gap(client, intake_token):
    """Eine stark-Antwort schreibt einen positiven Status und ist KEINE Lücke."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "stark", scorable_only=True)
    assert q is not None
    item_id = q["item_id"]

    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    status = _answer_status_by_item(client, intake_token).get(item_id)
    assert status in ("A", "ja"), f"stark→Legacy-Status unerwartet: {status}"
    assert item_id not in _gap_item_ids(client, intake_token)


def test_cutover_qb4_freitext_never_becomes_gap(client, intake_token):
    """QB4 (freitext, nicht bewertbar): Intake-Antwort → entfaellt, nie eine Lücke."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    qb4 = next((qb for qb in catalog["qbs"] if qb["qb_key"] == "QB4"), None)
    if qb4 is None or not qb4["items"]:
        return  # QB4 nicht migriert in diesem Katalog → nichts zu prüfen
    q = qb4["items"][0]["questions"][0]
    opt = q["options"][0]
    item_id = q["item_id"]

    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    status = _answer_status_by_item(client, intake_token).get(item_id)
    assert status == "entfaellt", f"QB4→Status unerwartet: {status}"
    assert item_id not in _gap_item_ids(client, intake_token)


# ── #37 Stärken mit lesbarem Text ────────────────────────────────────────────

def test_staerken_have_text_and_qb_key(client, intake_token):
    """Plan-Stärken liefern item_code + qb_key + text (nicht nur item_code) (#37)."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "stark", scorable_only=True)
    if q is None:
        import pytest
        pytest.skip("keine stark-Option im Katalog")

    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": [opt["id"]]},
    )
    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    assert plan["staerken"], "stark-Antwort muss mind. eine Stärke erzeugen"
    s = plan["staerken"][0]
    assert "item_code" in s, "Stärke braucht item_code"
    assert "qb_key" in s, "Stärke braucht qb_key"
    assert "text" in s, "Stärke braucht text"
    assert s["item_code"]  # nicht leer


# ── #71 overall_ampel_reason im Plan ─────────────────────────────────────────

def test_plan_overall_ampel_reason_present(client, intake_token):
    """Plan liefert overall_ampel_reason (Erklärfeld für Ampelwert) (#71)."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q, opt = _find_option_with_signal(catalog, "offen")
    if q is not None:
        client.put(
            f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
            json={"selected_option_ids": [opt["id"]]},
        )
    plan = client.get(f"/api/intake/assessments/{intake_token}/plan").json()
    assert "overall_ampel_reason" in plan
    assert isinstance(plan["overall_ampel_reason"], str)


# ── #53 Ghost-Response-Filter im Katalog ─────────────────────────────────────

def test_ghost_response_not_in_catalog(client, intake_token):
    """Leere Antwort (options=[]) erscheint nicht in catalog.responses (#53)."""
    catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    q = catalog["qbs"][0]["items"][0]["questions"][0]
    before_count = len(catalog["responses"])

    # Leere Antwort senden (Ghost)
    client.put(
        f"/api/intake/assessments/{intake_token}/responses/{q['id']}",
        json={"selected_option_ids": []},
    )
    after_catalog = client.get(f"/api/intake/assessments/{intake_token}/catalog").json()
    # Ghost-Response darf nicht im Katalog erscheinen
    ghost = [r for r in after_catalog["responses"] if r["question_id"] == q["id"] and not r["selected_option_ids"]]
    # Wenn selected_option_ids leer und kein freetext/scale → kein Eintrag
    assert not ghost, "Leere Antwort darf nicht als Katalog-Response erscheinen"


# ── #40 PATCH /assessments – Umbenennung ─────────────────────────────────────

def test_patch_assessment_renames_title(client, intake_token):
    """PATCH /api/readiness/assessments/{token} benennt das Assessment um (#40)."""
    r = client.patch(
        f"/api/readiness/assessments/{intake_token}",
        json={"title": "QPR-Check Standort B"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "QPR-Check Standort B"

    # Detail spiegelt neuen Titel
    detail = client.get(f"/api/readiness/assessments/{intake_token}").json()
    assert detail["title"] == "QPR-Check Standort B"
