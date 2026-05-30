"""Tests für POST /api/documents/batch — insbesondere serverseitiges
ZIP-Entpacken (Issue #242).

Fixture-Konventionen aus conftest.py:
  - client + onboarded_org: Org A, Inhaber eingeloggt
"""

from __future__ import annotations

import io
import zipfile


# ─── Hilfsfunktionen ────────────────────────────────────────────────────────


def _make_pdf_bytes(marker: str = "x") -> bytes:
    """Minimales, gültiges PDF für Tests (Marker erzwingt unterschiedliche Hashes)."""
    return (
        b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Marker ("
        + marker.encode("ascii", "ignore")
        + b") >>\nendobj\n%%EOF"
    )


def _make_zip(entries: list[tuple[str, bytes]]) -> bytes:
    """Baut ein In-Memory-ZIP aus (name, bytes)-Paaren."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return buf.getvalue()


def _batch_post(client, files_payload: list[tuple[str, bytes, str]]):
    """Sendet POST /api/documents/batch mit beliebig vielen Dateien.

    files_payload: Liste von (filename, bytes, content_type).
    """
    files = [("files", (fn, io.BytesIO(data), ctype)) for fn, data, ctype in files_payload]
    return client.post("/api/documents/batch", files=files)


# ─── ZIP-Entpacken ──────────────────────────────────────────────────────────


class TestZipUnpack:
    def test_zip_mit_drei_pdfs_liefert_drei_results(self, client, onboarded_org):
        archiv = _make_zip(
            [
                ("hygieneplan.pdf", _make_pdf_bytes("a")),
                ("dienstplan.pdf", _make_pdf_bytes("b")),
                ("notfall.pdf", _make_pdf_bytes("c")),
            ]
        )
        resp = _batch_post(client, [("bestand.zip", archiv, "application/zip")])
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["total"] == 3
        assert body["created"] == 3
        assert len(body["results"]) == 3
        for r in body["results"]:
            assert r["ok"] is True
            assert r["source"] == "zip:bestand.zip"
            assert r["filename"].endswith(".pdf")

    def test_zip_mit_path_traversal_member_wird_geskippt(self, client, onboarded_org):
        # Mix: ein gültiges Member + ein Path-Traversal-Member (muss übersprungen
        # werden, kein Result-Eintrag, kein Crash).
        archiv = _make_zip(
            [
                ("../etc/passwd.pdf", _make_pdf_bytes("evil")),
                ("ok.pdf", _make_pdf_bytes("ok")),
            ]
        )
        resp = _batch_post(client, [("bestand.zip", archiv, "application/zip")])
        assert resp.status_code == 201, resp.text
        body = resp.json()
        # Nur das gültige Member kommt durch.
        assert body["total"] == 1
        assert body["created"] == 1
        assert body["results"][0]["filename"] == "ok.pdf"
        assert body["results"][0]["source"] == "zip:bestand.zip"

    def test_zip_mit_member_groesser_50mb_wird_geskippt(
        self, client, onboarded_org, monkeypatch
    ):
        # 50-MB-Limit über monkeypatch herabsetzen, damit der Test schnell läuft.
        from app.api import documents as docs_api

        monkeypatch.setattr(docs_api, "_ZIP_MEMBER_MAX_BYTES", 1024)  # 1 KB
        big = b"A" * 4096  # > 1 KB
        small = _make_pdf_bytes("small")
        archiv = _make_zip([("gross.pdf", big), ("klein.pdf", small)])
        resp = _batch_post(client, [("mix.zip", archiv, "application/zip")])
        assert resp.status_code == 201, resp.text
        body = resp.json()
        # gross.pdf wird als skip-mit-Fehler verbucht, klein.pdf erfolgreich.
        gross = [r for r in body["results"] if r["filename"] == "gross.pdf"]
        klein = [r for r in body["results"] if r["filename"] == "klein.pdf"]
        assert len(gross) == 1
        assert gross[0]["ok"] is False
        assert "zu groß" in gross[0]["error"].lower() or "50 mb" in gross[0]["error"].lower()
        assert len(klein) == 1
        assert klein[0]["ok"] is True

    def test_zip_mit_hidden_files_und_macosx_wird_geskippt(self, client, onboarded_org):
        archiv = _make_zip(
            [
                ("__MACOSX/foo", b"junk"),
                (".DS_Store", b"junk"),
                ("echt.pdf", _make_pdf_bytes("real")),
            ]
        )
        resp = _batch_post(client, [("mac.zip", archiv, "application/zip")])
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["total"] == 1
        assert body["results"][0]["filename"] == "echt.pdf"

    def test_mix_direkt_und_zip(self, client, onboarded_org):
        archiv = _make_zip(
            [
                ("aus_zip_1.pdf", _make_pdf_bytes("z1")),
                ("aus_zip_2.pdf", _make_pdf_bytes("z2")),
            ]
        )
        resp = _batch_post(
            client,
            [
                ("direkt.pdf", _make_pdf_bytes("d"), "application/pdf"),
                ("bestand.zip", archiv, "application/zip"),
            ],
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["total"] == 3
        assert body["created"] == 3
        by_name = {r["filename"]: r for r in body["results"]}
        assert by_name["direkt.pdf"]["source"] == "direct"
        assert by_name["aus_zip_1.pdf"]["source"] == "zip:bestand.zip"
        assert by_name["aus_zip_2.pdf"]["source"] == "zip:bestand.zip"

    def test_kaputtes_zip_liefert_fehler_kein_crash(self, client, onboarded_org):
        resp = _batch_post(
            client, [("kaputt.zip", b"not-a-zip", "application/zip")]
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["total"] == 1
        assert body["created"] == 0
        assert body["results"][0]["ok"] is False
        assert "beschädigt" in body["results"][0]["error"].lower()
