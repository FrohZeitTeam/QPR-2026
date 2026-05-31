"""Tests Issue #266 — Versions-Historie fuer Document-Template-Drafts.

Deckt ab:
  - Save legt Version v1 an
  - Identischer Inhalt => no-op
  - Diff < 100 Zeichen => Merge in letzte Version (kein neuer Eintrag)
  - Diff >= 100 Zeichen => neue version_nr
  - max. 50 Versionen, alte werden abgeschnitten
  - List/Detail-Endpoints (mit/ohne content_html)
  - Restore ist additiv und setzt Draft-Inhalt zurueck
  - Tenant-Isolation: fremde Org -> 404
"""
from __future__ import annotations

import pytest

from app.models.document_template_draft import DocumentTemplateDraft
from app.repositories import document_template_version_repository as repo


@pytest.fixture()
def draft(db_session, onboarded_org):
    """Ein leerer Draft fuer die Org des onboarded user."""
    org_id = onboarded_org["org_id"]
    row = DocumentTemplateDraft(
        org_id=org_id,
        template_key="hygieneplan",
        content_html="",
        updated_by=onboarded_org["id"],
    )
    db_session.add(row)
    db_session.commit()
    db_session.refresh(row)
    return row


def _save(client, draft_id, content_html):
    return client.post(
        f"/api/cockpit/document-drafts/{draft_id}/versions",
        json={"content_html": content_html},
    )


# ── Save-Logik (Bloat-Schutz) ────────────────────────────────────────────────


def test_first_save_creates_version_1(client, draft):
    r = _save(client, draft.id, "<p>Hallo Welt — erste Fassung.</p>")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["version_nr"] == 1
    assert body["created_by_email"]


def test_identical_save_is_noop(client, draft):
    html = "<p>" + "A" * 200 + "</p>"
    r1 = _save(client, draft.id, html).json()
    r2 = _save(client, draft.id, html).json()
    assert r1["version_nr"] == r2["version_nr"] == 1
    # Nur eine Version in der Liste.
    listing = client.get(f"/api/cockpit/document-drafts/{draft.id}/versions").json()
    assert len(listing) == 1


def test_small_diff_merges_into_latest(client, draft):
    base = "<p>" + ("Hallo Welt. " * 50) + "</p>"  # ~600 Zeichen
    _save(client, draft.id, base)
    # Tippfehler-Korrektur — Diff < 100 Zeichen
    nudge = base.replace("Hallo Welt", "Hallo Erde", 1)  # 1 Mismatch
    r = _save(client, draft.id, nudge).json()
    assert r["version_nr"] == 1  # immer noch v1, nur Inhalt ueberschrieben

    detail = client.get(
        f"/api/cockpit/document-drafts/{draft.id}/versions/1"
    ).json()
    assert "Hallo Erde" in detail["content_html"]


def test_large_diff_creates_new_version(client, draft):
    _save(client, draft.id, "<p>Kurz.</p>")
    big = "<p>" + ("X" * 500) + "</p>"
    r = _save(client, draft.id, big).json()
    assert r["version_nr"] == 2


def test_bloat_protection_caps_at_50(client, draft, monkeypatch):
    # Schwelle kurz absenken, damit jeder Save eine neue Version wird.
    from app.services import template_version_service

    # Schwelle auf „nur exakt identisch ist klein" — jeder noch so kleine
    # Edit wird zur neuen Version (sonst landen 55 winzige Schritte in einer
    # einzigen Merge-Version und der Cap kann nicht greifen).
    monkeypatch.setattr(template_version_service, "MIN_SIMILARITY", 1.0)

    for i in range(55):
        _save(client, draft.id, f"<p>Iteration {i} {'-' * 200}</p>")

    listing = client.get(
        f"/api/cockpit/document-drafts/{draft.id}/versions"
    ).json()
    assert len(listing) == 50
    # Neueste version_nr = 55, aelteste verbleibend = 6.
    assert listing[0]["version_nr"] == 55
    assert listing[-1]["version_nr"] == 6


# ── Read-Endpoints ────────────────────────────────────────────────────────────


def test_list_versions_descending(client, draft, monkeypatch):
    from app.services import template_version_service

    # Schwelle auf „nur exakt identisch ist klein" — jeder noch so kleine
    # Edit wird zur neuen Version (sonst landen 55 winzige Schritte in einer
    # einzigen Merge-Version und der Cap kann nicht greifen).
    monkeypatch.setattr(template_version_service, "MIN_SIMILARITY", 1.0)

    for i in range(3):
        _save(client, draft.id, f"<p>v{i} {'-' * 200}</p>")

    listing = client.get(
        f"/api/cockpit/document-drafts/{draft.id}/versions"
    ).json()
    assert [v["version_nr"] for v in listing] == [3, 2, 1]
    # List-Form darf KEIN content_html mitschicken (Bloat-Schutz auf der Wire).
    assert "content_html" not in listing[0]


def test_version_detail_returns_html(client, draft):
    _save(client, draft.id, "<p>Beleg-Text.</p>")
    detail = client.get(
        f"/api/cockpit/document-drafts/{draft.id}/versions/1"
    ).json()
    assert detail["content_html"] == "<p>Beleg-Text.</p>"


def test_version_detail_404(client, draft):
    r = client.get(f"/api/cockpit/document-drafts/{draft.id}/versions/999")
    assert r.status_code == 404


# ── Restore ──────────────────────────────────────────────────────────────────


def test_restore_creates_additive_top_version(client, draft, db_session, monkeypatch):
    from app.services import template_version_service

    # Schwelle auf „nur exakt identisch ist klein" — jeder noch so kleine
    # Edit wird zur neuen Version (sonst landen 55 winzige Schritte in einer
    # einzigen Merge-Version und der Cap kann nicht greifen).
    monkeypatch.setattr(template_version_service, "MIN_SIMILARITY", 1.0)

    _save(client, draft.id, "<p>Alt — " + "A" * 200 + "</p>")
    _save(client, draft.id, "<p>Neu — " + "B" * 200 + "</p>")

    r = client.post(f"/api/cockpit/document-drafts/{draft.id}/restore/1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["restored_from_version_nr"] == 1
    assert body["new_version_nr"] == 3
    assert "Alt" in body["content_html"]

    # Draft-Tabelle muss den restored content tragen.
    db_session.expire_all()
    refreshed = db_session.get(DocumentTemplateDraft, draft.id)
    assert "Alt" in refreshed.content_html


def test_restore_unknown_version_404(client, draft):
    _save(client, draft.id, "<p>x</p>")
    r = client.post(f"/api/cockpit/document-drafts/{draft.id}/restore/42")
    assert r.status_code == 404


# ── Tenant-Isolation ──────────────────────────────────────────────────────────


def test_foreign_org_cannot_see_versions(client, draft, second_org_client):
    _save(client, draft.id, "<p>geheim</p>")
    # Aus der anderen Org darf NICHTS sichtbar sein — auch nicht die Existenz.
    r = second_org_client.get(
        f"/api/cockpit/document-drafts/{draft.id}/versions"
    )
    assert r.status_code == 404


def test_foreign_org_cannot_restore(client, draft, second_org_client):
    _save(client, draft.id, "<p>geheim</p>")
    r = second_org_client.post(
        f"/api/cockpit/document-drafts/{draft.id}/restore/1"
    )
    assert r.status_code == 404


# ── Service-Unit-Test (Diff-Funktion) ────────────────────────────────────────


def test_similarity_returns_full_ratio_for_identical():
    """Welle-2-Review: SequenceMatcher.ratio() statt Hamming-Praefix-Diff.

    Wichtig: ``_similarity`` muss kleine Mid-Document-Insertions als „klein"
    erkennen — die alte Hamming-Variante zaehlte das verschobene Suffix
    als Mismatch-Reihe und gab die Bloat-Schwelle de facto auf.
    """
    from app.services.template_version_service import _similarity

    assert _similarity("abc", "abc") == 1.0
    assert _similarity("", "") == 1.0
    # 1-Zeichen-Insertion in der Mitte: muss aehnlich, NICHT disjunkt sein.
    assert _similarity("abcdef", "abcXdef") > 0.9
    # voellig verschieden -> deutlich unter 0.5
    assert _similarity("aaaaaa", "bbbbbb") < 0.5


def test_similarity_handles_mid_document_insertion_for_long_text():
    """Regression: alte _diff_size lieferte fuer eine 1-Zeichen-Insertion in
    einem 1000-Zeichen-Dokument einen Diff weit ueber 100 (Hamming-Drift) und
    triggerte deshalb eine neue Version. ratio() liegt hier ueber 0.99 → Merge.
    """
    from app.services.template_version_service import _similarity, MIN_SIMILARITY

    base = "Lorem ipsum dolor sit amet. " * 40
    # Eine winzige Insertion mitten ins Dokument.
    nudged = base[:500] + "X" + base[500:]
    assert _similarity(base, nudged) >= MIN_SIMILARITY
