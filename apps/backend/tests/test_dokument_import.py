"""Tests fuer Dokument-First-Import (Issue #252).

Deckt:
  - POST /api/import/upload mit gemocktem Anthropic-Klassifikator
  - 503 wenn ANTHROPIC_API_KEY fehlt
  - 415 bei nicht-unterstuetztem MIME-Typ
  - 413 bei zu grossem Upload
  - 429 bei Rate-Limit (5 batches/h pro Org)
  - ZIP-Entpacken (zwei PDFs in einem ZIP)
  - PUT /api/import/items/{id}/bestaetigen erzeugt Document + verlinkt
  - PUT mit pflicht_id-Override ueberschreibt KI-Vorschlag
  - DELETE /api/import/items/{id} lehnt ab
  - Tenant-Isolation: Org B sieht/aendert Batches von Org A nicht
  - Role-Gate: Pflegekraft darf nicht uploaden
  - Halluzinations-Guard: erfundene pflicht_id wird verworfen
  - KI-Fehler einzelner Items killt nicht den ganzen Batch
"""
from __future__ import annotations

import io
import zipfile

import pytest

from app.core.settings import settings
from app.models.document import Document
from app.models.import_batch import ImportBatch, ImportItem
from app.services import dokument_classifier


# ── Atlas-Stub (kein echtes qm-research im Test) ───────────────────────────


class _StubPflicht:
    def __init__(self, pid: str, titel: str, kategorie: str = ""):
        self.id = pid
        self.titel = titel
        self.kategorie = kategorie


class _StubAtlasRepo:
    """Minimaler Atlas-Stub — liefert master_pflichten fuer den API-Layer."""

    def __init__(self, pflichten: list[_StubPflicht]):
        self._pflichten = pflichten

    @property
    def master_pflichten(self):
        return list(self._pflichten)


@pytest.fixture()
def atlas_stub(client):
    """Setzt app.state.atlas_repo auf einen kleinen Stub-Atlas."""
    repo = _StubAtlasRepo([
        _StubPflicht("qm.hygiene.001", "Hygieneplan", "hygiene"),
        _StubPflicht("qm.brand.001", "Brandschutz-Ordnung", "sicherheit"),
        _StubPflicht("qm.datenschutz.001", "Datenschutz-Konzept", "recht"),
    ])
    # Backup + Override
    original = getattr(client.app.state, "atlas_repo", None)
    client.app.state.atlas_repo = repo
    yield repo
    client.app.state.atlas_repo = original


# ── Klassifikator-Stub ─────────────────────────────────────────────────────


@pytest.fixture()
def classifier_stub(monkeypatch):
    """Mockt ``dokument_classifier.classify`` deterministisch.

    Setzt zusaetzlich ANTHROPIC_API_KEY, damit der is_enabled()-Gate passt.
    """
    monkeypatch.setattr(
        settings, "anthropic_api_key", "sk-ant-stub", raising=False,
    )
    calls = {"n": 0, "filenames": []}

    def _fake_classify(excerpt: str, dateiname: str, atlas):
        calls["n"] += 1
        calls["filenames"].append(dateiname)
        # Deterministisches Mapping: Dateiname enthaelt 'hygiene' -> Hygieneplan
        low = dateiname.lower()
        if "hygiene" in low:
            return dokument_classifier.ClassificationResult(
                pflicht_id="qm.hygiene.001",
                confidence=0.92,
                reasoning="Dateiname enthaelt 'hygiene'.",
            )
        if "brand" in low:
            return dokument_classifier.ClassificationResult(
                pflicht_id="qm.brand.001",
                confidence=0.81,
                reasoning="Dateiname referenziert Brandschutz.",
            )
        return dokument_classifier.ClassificationResult(
            pflicht_id=None,
            confidence=0.0,
            reasoning="Kein eindeutiger Hinweis.",
        )

    monkeypatch.setattr(dokument_classifier, "classify", _fake_classify)
    return calls


# ── Helpers ────────────────────────────────────────────────────────────────


def _make_pdf_bytes(label: str) -> bytes:
    """Minimaler PDF-Body — Inhalt egal, da Klassifikator gemockt."""
    return b"%PDF-1.4\n" + f"{label}-payload".encode() + b"\n%%EOF"


def _make_docx_bytes(label: str) -> bytes:
    return b"PK\x03\x04" + f"{label}-docx".encode() + b"\x00" * 64


def _make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


def _upload(client, *, name="bulk.zip", mime="application/zip", data=b"PK"):
    return client.post(
        "/api/import/upload",
        files={"file": (name, io.BytesIO(data), mime)},
    )


# ── Upload-Negative-Pfade ──────────────────────────────────────────────────


def test_upload_503_when_no_anthropic_key(
    client, onboarded_org, monkeypatch, atlas_stub,
):
    monkeypatch.setattr(settings, "anthropic_api_key", "", raising=False)
    response = _upload(client, data=_make_pdf_bytes("x"), mime="application/pdf", name="x.pdf")
    assert response.status_code == 503
    assert "ANTHROPIC_API_KEY" in response.json()["detail"]


def test_upload_415_unsupported_mime(
    client, onboarded_org, classifier_stub, atlas_stub,
):
    response = _upload(
        client,
        data=b"random",
        mime="application/x-msdownload",
        name="virus.exe",
    )
    assert response.status_code == 415
    assert classifier_stub["n"] == 0


def test_upload_413_too_large(
    client, onboarded_org, classifier_stub, atlas_stub, monkeypatch,
):
    # Wir patchen das Modul-Konstante damit der Test schnell bleibt.
    from app.api import import_dokumente as mod
    monkeypatch.setattr(mod, "MAX_UPLOAD_BYTES", 4096, raising=False)
    big = b"%PDF-1.4\n" + b"x" * 8192 + b"\n%%EOF"
    response = _upload(client, data=big, mime="application/pdf", name="big.pdf")
    assert response.status_code == 413


def test_upload_400_empty(
    client, onboarded_org, classifier_stub, atlas_stub,
):
    response = _upload(client, data=b"", mime="application/pdf", name="x.pdf")
    assert response.status_code == 400


def test_upload_rate_limit_per_org(
    client, onboarded_org, classifier_stub, atlas_stub, monkeypatch,
):
    from app.api import import_dokumente as mod
    monkeypatch.setattr(mod, "IMPORT_RATE_PER_HOUR", 2, raising=False)
    for i in range(2):
        r = _upload(
            client,
            data=_make_pdf_bytes(f"f{i}"),
            mime="application/pdf",
            name=f"f{i}.pdf",
        )
        assert r.status_code == 201, r.text

    r3 = _upload(
        client, data=_make_pdf_bytes("third"),
        mime="application/pdf", name="third.pdf",
    )
    assert r3.status_code == 429


# ── Upload-Erfolg ──────────────────────────────────────────────────────────


def test_upload_single_pdf_classifies(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    response = _upload(
        client,
        data=_make_pdf_bytes("hygiene-2026"),
        mime="application/pdf",
        name="hygieneplan_2026.pdf",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    batch_id = body["batch_id"]
    assert body["file_count"] == 1

    batch = db_session.query(ImportBatch).filter_by(id=batch_id).one()
    assert batch.status == "fertig"
    assert batch.classified_count == 1

    items = db_session.query(ImportItem).filter_by(batch_id=batch_id).all()
    assert len(items) == 1
    assert items[0].vorgeschlagene_pflicht_id == "qm.hygiene.001"
    assert items[0].confidence and items[0].confidence > 0.9
    assert items[0].status == "vorschlag"


def test_upload_zip_extracts_pdfs_and_docx(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    zip_bytes = _make_zip({
        "hygiene/hygieneplan.pdf": _make_pdf_bytes("h"),
        "brandschutz_ordnung.docx": _make_docx_bytes("b"),
        # Skip-Regeln: hidden, MACOSX, exe
        "__MACOSX/._junk": b"x",
        ".DS_Store": b"x",
        "ignored.txt": b"plain text",
    })
    response = _upload(
        client, data=zip_bytes,
        mime="application/zip", name="bundle.zip",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    # Nur die zwei .pdf/.docx duerfen reinkommen
    assert body["file_count"] == 2

    items = (
        db_session.query(ImportItem)
        .filter_by(batch_id=body["batch_id"])
        .order_by(ImportItem.id.asc()).all()
    )
    fnames = {i.dateiname for i in items}
    assert any("hygieneplan.pdf" in n for n in fnames)
    assert any("brandschutz_ordnung.docx" in n for n in fnames)
    # Beide klassifiziert
    pids = {i.vorgeschlagene_pflicht_id for i in items}
    assert pids == {"qm.hygiene.001", "qm.brand.001"}


def test_upload_zip_bad_returns_400(
    client, onboarded_org, classifier_stub, atlas_stub,
):
    """Kaputter ZIP-Header -> 400, nicht 500."""
    response = _upload(
        client, data=b"not-a-zip-content",
        mime="application/zip", name="kaputt.zip",
    )
    # Entweder 400 (BadZipFile) oder 400 (keine verarbeitbaren Dateien)
    assert response.status_code == 400


# ── GET Batch ──────────────────────────────────────────────────────────────


def test_get_batch_returns_items(
    client, onboarded_org, classifier_stub, atlas_stub,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    bid = r1.json()["batch_id"]
    r2 = client.get(f"/api/import/batches/{bid}")
    assert r2.status_code == 200, r2.text
    body = r2.json()
    assert body["status"] == "fertig"
    assert body["file_count"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["vorgeschlagene_pflicht_id"] == "qm.hygiene.001"


def test_get_batch_404_for_unknown(client, onboarded_org):
    r = client.get("/api/import/batches/9999")
    assert r.status_code == 404


# ── Bestaetigen ────────────────────────────────────────────────────────────


def test_bestaetigen_creates_document(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    bid = r1.json()["batch_id"]
    items = (
        db_session.query(ImportItem).filter_by(batch_id=bid).all()
    )
    iid = items[0].id

    r2 = client.put(f"/api/import/items/{iid}/bestaetigen", json={})
    assert r2.status_code == 200, r2.text
    body = r2.json()
    assert body["status"] == "bestaetigt"
    assert body["dokument_id"] is not None

    # Document existiert in der eigenen Org
    doc = db_session.query(Document).filter_by(id=body["dokument_id"]).one()
    assert doc.original_filename == "hygiene.pdf"

    # Batch-Counter inkrementiert
    batch = db_session.query(ImportBatch).filter_by(id=bid).one()
    assert batch.confirmed_count == 1


def test_bestaetigen_override_pflicht_id(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    bid = r1.json()["batch_id"]
    iid = db_session.query(ImportItem).filter_by(batch_id=bid).first().id

    r2 = client.put(
        f"/api/import/items/{iid}/bestaetigen",
        json={"pflicht_id": "qm.brand.001"},
    )
    assert r2.status_code == 200
    item = db_session.query(ImportItem).filter_by(id=iid).one()
    assert item.vorgeschlagene_pflicht_id == "qm.brand.001"


def test_bestaetigen_422_when_no_pflicht_anywhere(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    # Datei ohne Hinweis im Namen -> Stub liefert pflicht_id=None
    r1 = _upload(
        client, data=_make_pdf_bytes("unknown"),
        mime="application/pdf", name="random.pdf",
    )
    bid = r1.json()["batch_id"]
    iid = db_session.query(ImportItem).filter_by(batch_id=bid).first().id

    r2 = client.put(f"/api/import/items/{iid}/bestaetigen", json={})
    assert r2.status_code == 422


def test_bestaetigen_override_rejects_unknown_pflicht_id(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    """KRITISCH: Override mit pflicht_id, die NICHT im Atlas existiert,
    MUSS mit 422 abgelehnt werden — sonst landet jeder beliebige String
    als pflicht_id in der Dokumenten-Bibliothek (Datenmuell, manipulierter
    Frontend-Client, Tippfehler).
    """
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    bid = r1.json()["batch_id"]
    iid = db_session.query(ImportItem).filter_by(batch_id=bid).first().id

    r2 = client.put(
        f"/api/import/items/{iid}/bestaetigen",
        json={"pflicht_id": "qm.erfunden.999"},
    )
    assert r2.status_code == 422
    detail = r2.json().get("detail", "")
    assert "Atlas" in detail or "existiert nicht" in detail.lower()

    # Item bleibt im vorschlag-Status — kein Document erzeugt.
    item = db_session.query(ImportItem).filter_by(id=iid).one()
    assert item.status == "vorschlag"
    assert item.dokument_id is None


def test_bestaetigen_409_when_already_confirmed(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    iid = db_session.query(ImportItem).first().id
    client.put(f"/api/import/items/{iid}/bestaetigen", json={})
    r2 = client.put(f"/api/import/items/{iid}/bestaetigen", json={})
    assert r2.status_code == 409


# ── Ablehnen ───────────────────────────────────────────────────────────────


def test_ablehnen_marks_item(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    iid = db_session.query(ImportItem).first().id
    r = client.delete(f"/api/import/items/{iid}")
    assert r.status_code == 204

    item = db_session.query(ImportItem).filter_by(id=iid).one()
    assert item.status == "abgelehnt"
    assert item.storage_key is None


def test_ablehnen_409_when_bestaetigt(
    client, onboarded_org, classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    iid = db_session.query(ImportItem).first().id
    client.put(f"/api/import/items/{iid}/bestaetigen", json={})
    r2 = client.delete(f"/api/import/items/{iid}")
    assert r2.status_code == 409


# ── Tenant-Isolation ───────────────────────────────────────────────────────


def test_other_org_cannot_see_batch(
    client, onboarded_org, second_org_client,
    classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    bid = r1.json()["batch_id"]
    r2 = second_org_client.get(f"/api/import/batches/{bid}")
    assert r2.status_code == 404


def test_other_org_cannot_bestaetigen_item(
    client, onboarded_org, second_org_client,
    classifier_stub, atlas_stub, db_session,
):
    r1 = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    iid = db_session.query(ImportItem).first().id
    r2 = second_org_client.put(
        f"/api/import/items/{iid}/bestaetigen", json={},
    )
    assert r2.status_code == 404


# ── Role-Gate ──────────────────────────────────────────────────────────────


def _make_pflegekraft(db_session):
    from datetime import datetime
    from app.core.security import hash_password
    from app.models.user import User
    u = User(
        email="ma@muster.de",
        password_hash=hash_password("verysecret123"),
        first_name="MA",
        last_name="X",
        role="pflegekraft",
        org_id=1,
        is_active=True,
        verified_email_at=datetime.utcnow(),
    )
    db_session.add(u)
    db_session.commit()


def test_upload_forbidden_for_pflegekraft(
    client, onboarded_org, db_session, classifier_stub, atlas_stub,
):
    _make_pflegekraft(db_session)
    client.post("/auth/login", json={
        "email": "ma@muster.de", "password": "verysecret123",
    })
    r = _upload(
        client, data=_make_pdf_bytes("h"),
        mime="application/pdf", name="hygiene.pdf",
    )
    assert r.status_code == 403


# ── Klassifikator-Service-Unit-Tests ───────────────────────────────────────


def test_classifier_503_when_no_key(monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", "", raising=False)
    assert dokument_classifier.is_enabled() is False
    with pytest.raises(dokument_classifier.ClassifierUnavailable):
        dokument_classifier.classify("text", "file.pdf", [{"id": "x", "titel": "X"}])


def test_classifier_hallucination_guard(monkeypatch):
    """Wenn die KI eine erfundene pflicht_id liefert, MUSS pflicht_id=None
    zurueckkommen — sonst landet Schrott in unserer Dokument-Bibliothek."""
    monkeypatch.setattr(
        settings, "anthropic_api_key", "sk-ant-stub", raising=False,
    )

    class _FakeBlock:
        type = "tool_use"
        input = {
            "pflicht_id": "qm.erfunden.999",
            "confidence": 0.99,
            "reasoning": "scheinbar sicher",
        }

    class _FakeResp:
        content = [_FakeBlock()]

    class _FakeMessages:
        def create(self, **kwargs):
            return _FakeResp()

    class _FakeClient:
        def __init__(self, api_key):
            self.messages = _FakeMessages()

    class _FakeAnthropic:
        Anthropic = _FakeClient
        APIError = Exception

    import sys
    monkeypatch.setitem(sys.modules, "anthropic", _FakeAnthropic)

    result = dokument_classifier.classify(
        "auszug", "datei.pdf",
        [{"id": "qm.hygiene.001", "titel": "Hygieneplan"}],
    )
    assert result.pflicht_id is None
    assert result.confidence == 0.0
    assert "unbekannte Pflicht" in result.reasoning


def test_classifier_empty_atlas_returns_no_match(monkeypatch):
    monkeypatch.setattr(
        settings, "anthropic_api_key", "sk-ant-stub", raising=False,
    )
    result = dokument_classifier.classify("text", "f.pdf", [])
    assert result.pflicht_id is None
    assert "Kein Atlas-Inventar" in result.reasoning
