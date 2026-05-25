"""Tests für Modul 2: Dokumente + Prüfungsmappe.

Fixture-Konventionen aus conftest.py:
  - client + onboarded_org: Org A, Inhaber eingeloggt (Cookies gesetzt)
  - second_org_client: eigenständiger Client für Org B (eigene Cookie-Jar)
"""

from __future__ import annotations

import io
import zipfile


# ─── Hilfsfunktionen ────────────────────────────────────────────────────────

def _make_pdf_bytes() -> bytes:
    """Minimales, gültiges PDF für Tests."""
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF"


def _make_multipage_pdf(npages: int, title: str = "Doc") -> bytes:
    """Echtes, mehrseitiges PDF (ReportLab) — für die Gesamtmappe-Merge-Tests."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for p in range(npages):
        c.setFont("Helvetica", 14)
        c.drawString(72, 720, f"{title} — Seite {p + 1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def _upload(client, *, filename="test.pdf", content_type="application/pdf",
            title="Test-Dokument", doc_type="sonstiges", qb_key=None,
            valid_from=None, valid_until=None, data=None):
    if data is None:
        data = _make_pdf_bytes()
    fields = {"title": title, "doc_type": doc_type}
    if qb_key:
        fields["qb_key"] = qb_key
    if valid_from:
        fields["valid_from"] = valid_from
    if valid_until:
        fields["valid_until"] = valid_until
    return client.post(
        "/api/documents",
        files={"file": (filename, io.BytesIO(data), content_type)},
        data=fields,
    )


# ─── Upload ─────────────────────────────────────────────────────────────────

class TestUpload:
    def test_upload_pdf_201(self, client, onboarded_org):
        resp = _upload(client)
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["doc_type"] == "sonstiges"
        assert body["title"] == "Test-Dokument"
        assert body["original_filename"] == "test.pdf"
        assert body["content_type"] == "application/pdf"
        assert body["size_bytes"] > 0
        assert len(body["sha256"]) == 64

    def test_upload_plain_text_201(self, client, onboarded_org):
        resp = _upload(client, filename="notes.txt", content_type="text/plain",
                       data=b"Hallo Welt", doc_type="sonstiges")
        assert resp.status_code == 201, resp.text

    def test_upload_with_qb_key(self, client, onboarded_org):
        resp = _upload(client, qb_key="QB2", doc_type="hygieneplan",
                       title="Hygieneplan 2026")
        assert resp.status_code == 201, resp.text
        assert resp.json()["qb_key"] == "QB2"

    def test_upload_with_validity_dates(self, client, onboarded_org):
        resp = _upload(
            client,
            doc_type="fortbildungsnachweis",
            title="Schulung",
            valid_from="2026-01-01",
            valid_until="2026-12-31",
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["valid_from"] == "2026-01-01"
        assert body["valid_until"] == "2026-12-31"

    def test_upload_disallowed_content_type_415(self, client, onboarded_org):
        resp = _upload(
            client,
            filename="evil.exe",
            content_type="application/octet-stream",
            data=b"\x00\x01\x02",
        )
        assert resp.status_code == 415, resp.text

    def test_upload_requires_auth_401(self, db_session):
        """Ohne Cookie → 401."""
        from app.main import app
        from app.db.session import get_db
        from fastapi.testclient import TestClient

        def _override():
            yield db_session

        app.dependency_overrides[get_db] = _override
        with TestClient(app) as c:
            resp = _upload(c)
        app.dependency_overrides.clear()
        assert resp.status_code == 401, resp.text


# ─── List / Filter ──────────────────────────────────────────────────────────

class TestList:
    def test_list_empty(self, client, onboarded_org):
        resp = client.get("/api/documents")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_after_upload(self, client, onboarded_org):
        _upload(client, title="A")
        _upload(client, title="B")
        resp = client.get("/api/documents")
        assert resp.status_code == 200
        titles = {d["title"] for d in resp.json()}
        assert {"A", "B"}.issubset(titles)

    def test_filter_by_qb_key(self, client, onboarded_org):
        _upload(client, qb_key="QB1", title="QB1-Dok", doc_type="sonstiges")
        _upload(client, qb_key="QB2", title="QB2-Dok", doc_type="sonstiges")

        resp = client.get("/api/documents?qb_key=QB1")
        assert resp.status_code == 200
        results = resp.json()
        assert all(d["qb_key"] == "QB1" for d in results)
        assert any(d["title"] == "QB1-Dok" for d in results)

    def test_filter_by_doc_type(self, client, onboarded_org):
        _upload(client, doc_type="hygieneplan", title="Hygiene")
        _upload(client, doc_type="dienstplan", title="Dienst")

        resp = client.get("/api/documents?doc_type=hygieneplan")
        assert resp.status_code == 200
        results = resp.json()
        assert all(d["doc_type"] == "hygieneplan" for d in results)

    def test_filter_expiring_excludes_far_future(self, client, onboarded_org):
        # Dokument mit weit entferntem Ablaufdatum soll NICHT erscheinen
        _upload(client, valid_until="2099-12-31", title="Far Future")
        resp = client.get("/api/documents?expiring=true")
        assert resp.status_code == 200
        titles = [d["title"] for d in resp.json()]
        assert "Far Future" not in titles


# ─── Get Metadata ────────────────────────────────────────────────────────────

class TestGetMetadata:
    def test_get_by_id(self, client, onboarded_org):
        up = _upload(client, title="Mein Dok")
        assert up.status_code == 201
        doc_id = up.json()["id"]

        resp = client.get(f"/api/documents/{doc_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "Mein Dok"

    def test_get_nonexistent_404(self, client, onboarded_org):
        resp = client.get("/api/documents/99999")
        assert resp.status_code == 404


# ─── Download ────────────────────────────────────────────────────────────────

class TestDownload:
    def test_download_returns_bytes(self, client, onboarded_org):
        content = b"Das ist der Inhalt der Datei."
        up = _upload(client, data=content, filename="inhalt.txt",
                     content_type="text/plain")
        assert up.status_code == 201
        doc_id = up.json()["id"]

        resp = client.get(f"/api/documents/{doc_id}/download")
        assert resp.status_code == 200
        assert resp.content == content
        assert "text/plain" in resp.headers["content-type"]
        assert "inhalt.txt" in resp.headers.get("content-disposition", "")

    def test_download_nonexistent_404(self, client, onboarded_org):
        resp = client.get("/api/documents/99999/download")
        assert resp.status_code == 404


# ─── PATCH ───────────────────────────────────────────────────────────────────

class TestPatch:
    def test_patch_qb_key(self, client, onboarded_org):
        up = _upload(client)
        doc_id = up.json()["id"]

        resp = client.patch(f"/api/documents/{doc_id}", json={"qb_key": "QB3"})
        assert resp.status_code == 200
        assert resp.json()["qb_key"] == "QB3"

    def test_patch_title(self, client, onboarded_org):
        up = _upload(client, title="Alt")
        doc_id = up.json()["id"]

        resp = client.patch(f"/api/documents/{doc_id}", json={"title": "Neu"})
        assert resp.status_code == 200
        assert resp.json()["title"] == "Neu"

    def test_patch_nonexistent_404(self, client, onboarded_org):
        resp = client.patch("/api/documents/99999", json={"title": "X"})
        assert resp.status_code == 404


# ─── Soft-Delete ─────────────────────────────────────────────────────────────

class TestDelete:
    def test_delete_returns_204(self, client, onboarded_org):
        up = _upload(client)
        doc_id = up.json()["id"]

        resp = client.delete(f"/api/documents/{doc_id}")
        assert resp.status_code == 204

    def test_delete_then_404_on_get(self, client, onboarded_org):
        up = _upload(client)
        doc_id = up.json()["id"]

        client.delete(f"/api/documents/{doc_id}")

        resp = client.get(f"/api/documents/{doc_id}")
        assert resp.status_code == 404

    def test_delete_then_404_on_download(self, client, onboarded_org):
        up = _upload(client)
        doc_id = up.json()["id"]

        client.delete(f"/api/documents/{doc_id}")

        resp = client.get(f"/api/documents/{doc_id}/download")
        assert resp.status_code == 404

    def test_delete_nonexistent_404(self, client, onboarded_org):
        resp = client.delete("/api/documents/99999")
        assert resp.status_code == 404

    def test_deleted_not_in_list(self, client, onboarded_org):
        up = _upload(client, title="Zu löschen")
        doc_id = up.json()["id"]
        client.delete(f"/api/documents/{doc_id}")

        resp = client.get("/api/documents")
        assert resp.status_code == 200
        ids = [d["id"] for d in resp.json()]
        assert doc_id not in ids


# ─── Prüfungsmappe ───────────────────────────────────────────────────────────

class TestMappe:
    def test_mappe_zip_empty_org(self, client, onboarded_org):
        """Mappe auch ohne Dokumente erzeugt ein ZIP mit Deckblatt."""
        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200
        assert resp.headers.get("content-type", "").startswith("application/zip")

        zdata = io.BytesIO(resp.content)
        with zipfile.ZipFile(zdata) as zf:
            names = zf.namelist()
        assert "00_Deckblatt_Inhaltsverzeichnis.pdf" in names

    def test_mappe_zip_contains_uploaded_doc(self, client, onboarded_org):
        content = b"Inhalt fuer mappe"
        _upload(client, data=content, qb_key="QB1", doc_type="hygieneplan",
                title="Hygieneplan fuer Mappe", filename="hygiene.pdf")

        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200

        zdata = io.BytesIO(resp.content)
        with zipfile.ZipFile(zdata) as zf:
            names = zf.namelist()

        assert "00_Deckblatt_Inhaltsverzeichnis.pdf" in names
        # QB1-Ordner muss existieren
        assert any("QB1_Allgemeine_und_risikobezogene_Aspekte/" in n for n in names), names

    def test_mappe_zip_contains_checklist(self, client, onboarded_org):
        """Mappe enthält die Checkliste der offenen Punkte."""
        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            names = zf.namelist()
        assert "00_Checkliste_Offene_Punkte.pdf" in names

    def test_mappe_zip_slash_in_filename_no_phantom_folder(self, client, onboarded_org):
        """Regression: Slash im Dateinamen darf KEINEN Phantom-Unterordner erzeugen."""
        _upload(client, data=b"slash test", qb_key="QB1", doc_type="sonstiges",
                title="Stammblatt / Notfalldatenblatt",
                filename="Stammblatt / Notfalldatenblatt.pdf")

        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            names = zf.namelist()

        # Genau eine Pfadebene unter dem QB-Ordner (Ordner/Datei) — kein "/" mehr im Dateinamen
        qb_entries = [n for n in names if n.startswith("QB1_")]
        assert qb_entries, names
        for n in qb_entries:
            assert n.count("/") == 1, f"Phantom-Unterordner: {n}"

    def test_mappe_zip_no_qb_folder(self, client, onboarded_org):
        """Dokument ohne QB-Key landet in 00_Ohne_Zuordnung/."""
        _upload(client, data=b"keine qb", doc_type="sonstiges",
                title="Kein QB", filename="kein_qb.txt",
                content_type="text/plain")

        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200

        zdata = io.BytesIO(resp.content)
        with zipfile.ZipFile(zdata) as zf:
            names = zf.namelist()

        assert any("00_Ohne_Zuordnung/" in n for n in names), names

    def test_mappe_zip_qb_filter(self, client, onboarded_org):
        """qb_filter beschränkt Inhalt auf die angegebenen QB-Schlüssel."""
        _upload(client, qb_key="QB1", doc_type="sonstiges", title="QB1-Dok",
                filename="qb1.pdf")
        _upload(client, qb_key="QB2", doc_type="sonstiges", title="QB2-Dok",
                filename="qb2.pdf")

        resp = client.post(
            "/api/documents/mappe.zip",
            json={"qb_filter": ["QB1"]},
        )
        assert resp.status_code == 200

        zdata = io.BytesIO(resp.content)
        with zipfile.ZipFile(zdata) as zf:
            names = zf.namelist()

        assert any("QB1_Allgemeine_und_risikobezogene_Aspekte/" in n for n in names), names
        # QB2 darf NICHT direkt im ZIP auftauchen (nur wenn qb_filter QB2 enthält)
        # QB2-Ordner sollte nicht da sein
        assert not any("QB2_" in n for n in names), names

    def test_mappe_zip_cover_pdf_is_valid(self, client, onboarded_org):
        """Deckblatt-Eintrag im ZIP muss mit dem PDF-Magic-Header beginnen."""
        resp = client.post("/api/documents/mappe.zip", json={})
        assert resp.status_code == 200

        zdata = io.BytesIO(resp.content)
        with zipfile.ZipFile(zdata) as zf:
            cover = zf.read("00_Deckblatt_Inhaltsverzeichnis.pdf")

        assert cover[:4] == b"%PDF", "Deckblatt ist kein gültiges PDF"

    def test_mappe_pdf_navigable_outline_and_page_numbers(self, client, onboarded_org):
        """P1-Regression: Die Gesamtmappe-PDF muss navigierbar sein —
        PDF-Lesezeichen (Outline) je Dokument + durchlaufende Seitenzahlen
        („Seite X von N") als Overlay auf jeder Seite.
        """
        from pypdf import PdfReader

        _upload(client, data=_make_multipage_pdf(3, "Risiko"), qb_key="QB1",
                doc_type="hygieneplan", title="Risikoanalyse", filename="risiko.pdf")
        _upload(client, data=_make_multipage_pdf(4, "Hygiene"), qb_key="QB5",
                doc_type="hygieneplan", title="Hygieneplan 2026", filename="hygiene.pdf")

        resp = client.post("/api/documents/mappe.pdf", json={})
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("content-type", "").startswith("application/pdf")

        reader = PdfReader(io.BytesIO(resp.content))
        total = len(reader.pages)
        # Deckblatt(1) + Checkliste(1) + Prüfer-Item-Index (P6b, mehrseitig) + 3 + 4 Belege.
        # Item-Index-Seitenzahl hängt vom Katalogumfang ab → strukturbewusst statt fix.
        assert total >= 9, total

        # Outline vorhanden und enthält die Dokumenttitel.
        assert len(reader.outline) > 0, "kein PDF-Lesezeichen erzeugt"

        def _flatten(items, out):
            for it in items:
                if isinstance(it, list):
                    _flatten(it, out)
                else:
                    out.append(it.title)
            return out

        titles = _flatten(reader.outline, [])
        assert "Risikoanalyse" in titles
        assert "Hygieneplan 2026" in titles

        # Durchlaufende Seitenzahlen auf jeder Seite (Stichprobe Anfang/Mitte/Ende).
        for i in (0, total // 2, total - 1):
            text = reader.pages[i].extract_text() or ""
            assert f"Seite {i + 1} von {total}" in text, f"Seitenzahl fehlt auf Seite {i + 1}"

        # TOC-Startseite je Eingebettetem: Outline-Ziel von „Risikoanalyse" muss
        # mit der im Deckblatt genannten Startseite übereinstimmen (Konsistenz).
        risiko = next(
            it for it in _outline_leaves(reader.outline) if it.title == "Risikoanalyse"
        )
        risiko_page = reader.get_destination_page_number(risiko) + 1
        # Die Startseite muss in der Vor-Matter (Deckblatt-TOC + Prüfer-Item-Index, P6a/b)
        # genau so genannt sein wie das Outline-Ziel — egal auf welcher Vor-Seite
        # (das Coverage-Deckblatt kann mehrseitig sein). Scannt alle Seiten VOR dem Beleg.
        front = "".join((reader.pages[p].extract_text() or "") for p in range(risiko_page - 1))
        assert f"S. {risiko_page}" in front, f"TOC/Index nennt Startseite S.{risiko_page} nicht"


def _outline_leaves(items):
    out = []
    for it in items:
        if isinstance(it, list):
            out.extend(_outline_leaves(it))
        else:
            out.append(it)
    return out


# ─── Tenant-Isolation ────────────────────────────────────────────────────────

class TestTenantIsolation:
    """Org B darf Dokumente von Org A nicht sehen, herunterladen oder löschen."""

    def _upload_for_org_a(self, client_a, onboarded_org):
        up = _upload(client_a, title="Org-A-Dok")
        assert up.status_code == 201, up.text
        return up.json()["id"]

    def test_get_foreign_doc_404(self, client, onboarded_org, second_org_client):
        doc_id = self._upload_for_org_a(client, onboarded_org)
        resp = second_org_client.get(f"/api/documents/{doc_id}")
        assert resp.status_code == 404

    def test_download_foreign_doc_404(self, client, onboarded_org, second_org_client):
        doc_id = self._upload_for_org_a(client, onboarded_org)
        resp = second_org_client.get(f"/api/documents/{doc_id}/download")
        assert resp.status_code == 404

    def test_delete_foreign_doc_404(self, client, onboarded_org, second_org_client):
        doc_id = self._upload_for_org_a(client, onboarded_org)
        resp = second_org_client.delete(f"/api/documents/{doc_id}")
        assert resp.status_code == 404

    def test_patch_foreign_doc_404(self, client, onboarded_org, second_org_client):
        doc_id = self._upload_for_org_a(client, onboarded_org)
        resp = second_org_client.patch(
            f"/api/documents/{doc_id}", json={"title": "Hack"}
        )
        assert resp.status_code == 404

    def test_list_shows_only_own_docs(self, client, onboarded_org, second_org_client):
        """Org B's list darf Org A's Dokumente nicht zurückgeben."""
        doc_id = self._upload_for_org_a(client, onboarded_org)

        resp = second_org_client.get("/api/documents")
        assert resp.status_code == 200
        ids = [d["id"] for d in resp.json()]
        assert doc_id not in ids
