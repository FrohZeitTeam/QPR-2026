"""Tests für die Dokument-Generierung (Phase 1, TEMPLATE-Vorlagen)."""

from __future__ import annotations

import pytest


def _weasyprint_ok() -> bool:
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


_weasy = pytest.mark.skipif(
    not _weasyprint_ok(),
    reason="WeasyPrint-Systembibliotheken nicht verfügbar (lokal: DYLD_FALLBACK_LIBRARY_PATH setzen)",
)


def test_list_generator_templates(client, onboarded_org):
    r = client.get("/api/generator/templates")
    assert r.status_code == 200, r.text
    templates = r.json()
    ids = {t["id"] for t in templates}
    assert {"hygieneplan", "fortbildungsplan", "beschwerdeformular"} <= ids
    for t in templates:
        assert t["classification"] in ("TEMPLATE", "HYBRID", "KI")


def test_generate_unknown_template_404(client, onboarded_org):
    r = client.post("/api/generator/generate", json={"template_id": "gibtsnicht"})
    assert r.status_code == 404, r.text


# ── #28: 1a-only-Vorlagen für 1b sperren ────────────────────────────────────

def test_1a_only_templates_blocked_for_1b(second_org_client):
    """1b-Org darf 1a-spezifische Vorlagen weder gelistet bekommen noch erzeugen."""
    listed = {t["id"] for t in second_org_client.get("/api/generator/templates").json()}
    for tid in ("pflegeplanung", "anleitungsplan_patient", "leitlinien_nutzungsnachweis"):
        assert tid not in listed, f"{tid} darf 1b NICHT angeboten werden"
        r = second_org_client.post("/api/generator/generate", json={"template_id": tid})
        assert r.status_code == 422, f"{tid}: erwartet 422, bekam {r.status_code} ({r.text})"
    # betreuungsplanung_1b ist das 1b-Pendant und MUSS verfügbar sein
    assert "betreuungsplanung_1b" in listed


# ── #39: kein stiller Overwrite einer freigegebenen Version ──────────────────

def _patch_render(monkeypatch):
    """render_pdf umgehen (WeasyPrint-Systemlibs lokal nicht verfügbar)."""
    monkeypatch.setattr(
        "app.services.document_generator.render_pdf",
        lambda *a, **k: b"%PDF-1.4\n%%EOF\n",
    )


def test_regenerate_over_released_blocked_without_overwrite(client, onboarded_org, monkeypatch):
    _patch_render(monkeypatch)
    # 1) generieren → Entwurf
    d1 = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    assert d1["status"] == "entwurf"
    # 2) freigeben
    rel = client.post(f"/api/documents/{d1['id']}/release", json={})
    assert rel.status_code == 200, rel.text

    # 3) erneut generieren OHNE overwrite → 409, freigegebenes Dokument bleibt
    r = client.post("/api/generator/generate", json={"template_id": "hygieneplan"})
    assert r.status_code == 409, r.text
    assert client.get(f"/api/documents/{d1['id']}").status_code == 200


def test_regenerate_with_overwrite_creates_new_version(client, onboarded_org, monkeypatch):
    _patch_render(monkeypatch)
    d1 = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    client.post(f"/api/documents/{d1['id']}/release", json={})

    # mit overwrite=true → neue Version (v2) in derselben Gruppe, v1 bleibt erhalten
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "overwrite": True},
    )
    assert r.status_code == 201, r.text
    d2 = r.json()
    assert d2["id"] != d1["id"]
    assert d2["version"] == 2
    assert d2["status"] == "entwurf"
    # Alte freigegebene Version unverändert abrufbar (kein Datenverlust)
    old = client.get(f"/api/documents/{d1['id']}").json()
    assert old["status"] == "freigegeben"
    assert old["version"] == 1


def test_regenerate_replaces_plain_draft(client, onboarded_org, monkeypatch):
    """Reine Entwürfe (nicht freigegeben) werden weiterhin ersetzt — erwartetes
    Iterationsverhalten, kein 409."""
    _patch_render(monkeypatch)
    d1 = client.post("/api/generator/generate", json={"template_id": "hygieneplan"}).json()
    r = client.post("/api/generator/generate", json={"template_id": "hygieneplan"})
    assert r.status_code == 201, r.text
    assert r.json()["id"] != d1["id"]
    # alter Entwurf ist ersetzt (soft-deleted) → 404
    assert client.get(f"/api/documents/{d1['id']}").status_code == 404


@_weasy
def test_generate_hygieneplan_lands_in_mappe(client, onboarded_org):
    r = client.post(
        "/api/generator/generate",
        json={"template_id": "hygieneplan", "context": {"leitung_name": "Maria Klein"}},
    )
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["doc_type"] == "hygieneplan"
    assert doc["qb_key"] == "QB5"
    assert doc["title"].startswith("[ENTWURF]")
    assert doc["content_type"] == "application/pdf"

    # taucht in der Dokumentliste (Prüfungsmappe) auf
    docs = client.get("/api/documents").json()
    assert any(d["id"] == doc["id"] for d in docs)

    # Im Demo-Tarif (pilot = Default) → Download gesperrt (403); Vorschau nutzbar
    dl = client.get(f"/api/documents/{doc['id']}/download")
    assert dl.status_code == 403

    # Vorschau liefert Seitenzahl
    preview = client.get(f"/api/documents/{doc['id']}/preview")
    assert preview.status_code == 200
    assert preview.json()["page_count"] >= 1


@_weasy
def test_generated_doc_links_as_evidence(seeded_client_gen, db_session):
    from app.models.readiness import ReadinessAnswerEvidence

    client = seeded_client_gen
    aid = client.post("/api/readiness/assessments", json={"title": "T"}).json()["id"]
    item_id = client.get("/api/catalog/active").json()["aspects"][0]["items"][0]["id"]
    answer_id = client.put(
        f"/api/readiness/assessments/{aid}/answers/{item_id}",
        json={"status": "offen"},
    ).json()["id"]

    r = client.post(
        "/api/generator/generate",
        json={"template_id": "fortbildungsplan", "assessment_id": aid, "answer_id": answer_id,
              "context": {"jahr": "2026"}},
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # Evidence-Verknüpfung in der DB prüfen
    link = (
        db_session.query(ReadinessAnswerEvidence)
        .filter(
            ReadinessAnswerEvidence.answer_id == answer_id,
            ReadinessAnswerEvidence.document_id == doc_id,
        )
        .first()
    )
    assert link is not None, "Generiertes Dokument sollte als Nachweis verknüpft sein"


@pytest.fixture()
def seeded_client_gen(client, db_session, onboarded_org):
    from seed.seed_checklists import seed_from_files
    seed_from_files(db_session)
    return client


# ─── Alle Vorlagen rendern (beide Prüfteile) ─────────────────────────────────


class _FakeOrg:
    def __init__(self, pruefteil: str):
        self.name = "Test Pflegedienst GmbH"
        self.ik_number = "123456789"
        self.street = "Musterweg 1"
        self.postal_code = "12345"
        self.city = "Musterstadt"
        self.contact_email = "info@test.de"
        self.pruefteil = pruefteil


@_weasy
@pytest.mark.parametrize("pruefteil", ["1a", "1b"])
@pytest.mark.parametrize(
    "tdef",
    [
        t for t in
        __import__("app.services.document_generator", fromlist=["REGISTRY"]).REGISTRY
        if t.classification == "TEMPLATE"
    ],
    ids=lambda t: t.id,
)
def test_all_registry_templates_render(tdef, pruefteil):
    """Rendert alle TEMPLATE-Vorlagen (ohne KI-Dependency).

    HYBRID- und KI-Vorlagen werden in test_generator_ki.py mit gemocktem
    ki_service getestet — hier ausgeschlossen, da sie ki_service.is_enabled()
    / generate_section() benötigen würden.
    """
    from app.services import document_generator as dg

    org = _FakeOrg(pruefteil)
    ctx = dg._build_context(
        org, tdef, {"leitung_name": "L. Beispiel", "jahr": "2026", "rolle": "Pflegefachkraft"}
    )
    pdf = dg.render_pdf(tdef, ctx)
    assert pdf[:5] == b"%PDF-", f"{tdef.id} ({pruefteil}) rendert kein gültiges PDF"


def test_1b_blockt_klinische_1a_vorlagen():
    """Reine Betreuungsdienste (1b) dürfen 1a-klinische Vorlagen weder sehen noch erzeugen."""
    from app.services import document_generator as dg

    klinisch = ["fem_dokumentation", "pflegeanamnese", "sturzprotokoll", "hautbefund_verlaufsbogen"]
    ids_1b = {t.id for t in dg.list_templates("1b")}
    ids_1a = {t.id for t in dg.list_templates("1a")}
    for tid in klinisch:
        assert tid not in ids_1b, f"{tid} darf 1b nicht angeboten werden"
        assert tid in ids_1a, f"{tid} muss 1a angeboten werden"
    # QB5/QM-Hygiene-Vorlagen bleiben für 1b sichtbar (1b-QB3 = QM & Hygiene)
    assert "hygieneplan" in ids_1b


def test_risikoassessment_1b_ohne_klinische_skalen():
    """1b (Betreuungsdienst) darf keine klinischen Pflege-Skalen enthalten; 1a schon."""
    from app.services import document_generator as dg

    tdef = dg.get_template("risikoassessment_bogen")
    # Tatsächliche Skalen-NUTZUNG (nicht die erklärende Negativ-Erwähnung im Hinweis).
    klinische_nutzung = (
        "Dekubitusrisiko", "Eingesetztes Instrument", "Gewicht / BMI",
        "Mangelernährung", "Schmerzintensität",
    )

    html_1a = dg._env.get_template(tdef.template).render(
        **dg._build_context(_FakeOrg("1a"), tdef, {"jahr": "2026"})
    )
    html_1b = dg._env.get_template(tdef.template).render(
        **dg._build_context(_FakeOrg("1b"), tdef, {"jahr": "2026"})
    )
    assert any(k in html_1a for k in klinische_nutzung), "1a sollte klinische Skalen nutzen"
    for k in klinische_nutzung:
        assert k not in html_1b, f"1b nutzt klinisches Instrument '{k}'"
    assert "Betreuungsdienst" in html_1b
    assert "Beobachtung im Alltag" in html_1b
