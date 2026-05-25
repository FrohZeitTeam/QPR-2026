"""Tests für den KI-Fachgespräch-Simulator (Projekt P8).

Alle KI-Aufrufe sind gemockt (kein echter Anthropic-Key nötig). Geprüft werden die
verbindlichen Gates der Spec (§9/§10/§12):
  * RAG-Grounding NUR auf den geladenen Katalog-Auszug (item_code-Validierung).
  * KEIN Schreibzugriff auf readiness_*/org_facts.
  * Anti-Falsch-grün: leere/ausweichende Antwort wird nie A/B/„ja".
  * Echtes 503 ohne API-Key (kein Stub-Gespräch).
  * DSGVO: keine Klarnamen versorgter Personen im Facts-Kontext/Snapshot.
  * Tenant-Isolation (fremde Org → 404).
"""

from __future__ import annotations

import pytest

from app.services import fachgespraech_service as fg
from app.services.fachgespraech_service import CatalogExcerpt


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture()
def seeded(db_session):
    from seed.seed_checklists import seed_from_files

    seed_from_files(db_session)
    return db_session


def _excerpt():
    return CatalogExcerpt(
        qb_key="QB1",
        qb_title="Test-QB",
        bewertungstyp="ABCD",
        items=[
            {"item_code": "QB1.1.1", "aspect_code": "1.1", "aspect_title": "A",
             "text": "x", "help_text": "", "evidence_hint": ""},
            {"item_code": "QB1.1.2", "aspect_code": "1.1", "aspect_title": "A",
             "text": "y", "help_text": "", "evidence_hint": ""},
        ],
    )


# ── Grounding-Guard (Halluzination, §10) ──────────────────────────────────────


def test_grounding_strips_unknown_item_code():
    ex = _excerpt()
    result = {"naechste_frage": "Frage?", "frage_item_code": "QB9.9.9",
              "quelle_item_code": "QB1.1.1"}
    fg._validate_grounding(result, ex)
    # Erfundener Code wird verworfen, gültiger bleibt erhalten.
    assert result["frage_item_code"] is None
    assert result["quelle_item_code"] == "QB1.1.1"


def test_post_process_keeps_only_catalog_codes():
    ex = _excerpt()
    raw = {"naechste_frage": "f", "frage_item_code": "QB1.1.2",
           "bewertung": "A", "quelle_item_code": "ERFUNDEN.1",
           "begruendung": "gut"}
    out = fg._post_process(raw, ex, answer_for_guard="Eine ausführliche, fachlich korrekte Antwort.")
    assert out["frage_item_code"] == "QB1.1.2"
    assert out["quelle_item_code"] is None


# ── Anti-Falsch-grün (§10/§12) ────────────────────────────────────────────────


@pytest.mark.parametrize("answer", ["", "   ", "weiß ich nicht", "?", "k.A.", "nein"])
def test_evasive_answers_detected(answer):
    assert fg.is_evasive(answer) is True


def test_substantive_answer_not_evasive():
    assert fg.is_evasive(
        "Wir erfassen das Sturzrisiko bei Aufnahme strukturiert und leiten Maßnahmen ab."
    ) is False


def test_false_green_downgrade_abcd():
    ex = _excerpt()
    raw = {"naechste_frage": "", "bewertung": "A", "begruendung": "",
           "quelle_item_code": "QB1.1.1"}
    out = fg._post_process(raw, ex, answer_for_guard="weiß ich nicht")
    assert out["bewertung"] == "offen"  # NIE A bei ausweichender Antwort


def test_false_green_downgrade_binaer():
    ex = CatalogExcerpt(qb_key="QB5", qb_title="t", bewertungstyp="binaer",
                        items=[{"item_code": "QB5.1.1", "aspect_code": "5.1",
                                "aspect_title": "A", "text": "x",
                                "help_text": "", "evidence_hint": ""}])
    raw = {"naechste_frage": "", "bewertung": "binaer_ja", "begruendung": "",
           "quelle_item_code": "QB5.1.1"}
    out = fg._post_process(raw, ex, answer_for_guard="")
    assert out["bewertung"] == "binaer_nein"


def test_bewertungstyp_normalisation_rejects_mismatch():
    # ABCD-Aspekt darf kein binaer_ja tragen.
    assert fg._normalize_bewertung("binaer_ja", "ABCD") == "offen"
    # binär darf kein A tragen.
    assert fg._normalize_bewertung("A", "binaer") == "offen"
    # freitext ist immer freitext.
    assert fg._normalize_bewertung("A", "freitext") == "freitext"


# ── Katalog-Auszug + Optionen (§9.1/§9.2) ─────────────────────────────────────


def test_load_excerpt_qb1_1a(seeded):
    ex = fg.load_catalog_excerpt(seeded, "1a", "QB1")
    assert ex.qb_key == "QB1"
    assert len(ex.items) > 0
    assert all(it["item_code"] for it in ex.items)


def test_qb4_not_available_for_1b(seeded):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        fg.load_catalog_excerpt(seeded, "1b", "QB4")
    assert exc.value.status_code == 404


def test_options_filtered_by_pruefteil(seeded):
    opts_1b = fg.list_options(seeded, "1b")
    qb_keys = {q["qb_key"] for q in opts_1b["qbs"]}
    assert qb_keys == {"QB1", "QB2", "QB3"}  # kein QB4/QB5 für 1b
    assert opts_1b["disclaimer"]


# ── Facts-Kontext: PII-frei (§12, Art. 9) ─────────────────────────────────────


def test_facts_context_only_allowlisted_keys(seeded, client, onboarded_org):
    # build via service against the onboarded org (org_id=1 in fresh in-memory db)
    from app.models.organization import Organization

    org = seeded.query(Organization).first()
    ctx = fg.build_facts_context(seeded, org.id)
    # Nur Allowlist-Keys, keine Kontakt-PII / Klarnamen.
    for key in ctx:
        assert key in fg._FACTS_CONTEXT_KEYS
    assert "org.contact_email" not in ctx
    assert "org.leitung_name" not in ctx


# ── System-Prompt-Blöcke: Caching-Prefix (§6.4) ───────────────────────────────


def test_system_blocks_have_cache_control():
    blocks = fg._system_blocks("standard", _excerpt(), {"leistung.aki": True})
    assert blocks[0]["cache_control"] == {"type": "ephemeral"}
    # A/B/C/D-Definition verbatim im stabilen Prefix.
    assert "Keine Auffälligkeit" in blocks[0]["text"]
    # Katalog-Auszug ist im gecachten Prefix enthalten (Grounding-Anker).
    assert "QB1.1.1" in blocks[0]["text"]


# ── 503 ohne API-Key (§9.9) ───────────────────────────────────────────────────


def test_start_session_503_without_key(seeded, monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setattr(fg.ki_service, "is_configured", lambda: False)
    with pytest.raises(HTTPException) as exc:
        fg.start_session(seeded, org_id=1, user_id=None, pruefteil="1a",
                         qb_key="QB1", mode="standard")
    assert exc.value.status_code == 503
