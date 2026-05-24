"""Tests für den QB1-Intake-Seed (objektive Bestandsaufnahme, Teil 1a).

Nutzt db_session aus conftest. Der Katalog (seed_checklists) wird ZUERST
geseedet, damit die checklist_items existieren und die intake-item_codes
aufgelöst werden können.
"""

from __future__ import annotations

import pytest

from seed.seed_checklists import seed_from_files
from seed.seed_intake import (
    _VALID_SIGNALS,
    _VALID_TEMPLATE_IDS,
    seed_intake,
)
from app.models.checklist import ChecklistAspect, ChecklistItem
from app.models.intake import IntakeOption, IntakeOptionAction, IntakeQuestion
from app.repositories.checklist_repository import get_active_version


@pytest.fixture()
def catalog_db(db_session):
    """db_session mit geseedetem Katalog (Voraussetzung für den Intake-Seed)."""
    seed_from_files(db_session)
    return db_session


def _active_qb1_1a_item_ids(db) -> dict[str, int]:
    """item_code → id aller QB1-Items der aktiven 1a-Version."""
    cv = get_active_version(db, "1a")
    assert cv is not None
    rows = (
        db.query(ChecklistItem.item_code, ChecklistItem.id)
        .join(ChecklistAspect, ChecklistItem.aspect_id == ChecklistAspect.id)
        .filter(
            ChecklistAspect.version_id == cv.id,
            ChecklistAspect.qb_key == "QB1",
        )
        .all()
    )
    return {code: iid for code, iid in rows}


def test_seed_intake_creates_questions(catalog_db):
    """Erster Seed legt Fragen/Optionen/Aktionen an, ohne Items zu skippen."""
    stats = seed_intake(catalog_db)
    assert stats["questions"] > 0
    assert stats["options"] > 0
    assert stats["actions"] > 0
    # Alle YAML-item_codes müssen in der aktiven 1a-Version existiert haben.
    assert stats["skipped_items"] == 0
    # Alle dokument-Targets sind valide → nichts übersprungen.
    assert stats["skipped_actions"] == 0


def test_seed_intake_idempotent(catalog_db):
    """Zweimaliger Seed darf keine Duplikate erzeugen."""
    seed_intake(catalog_db)
    q1 = catalog_db.query(IntakeQuestion).count()
    o1 = catalog_db.query(IntakeOption).count()
    a1 = catalog_db.query(IntakeOptionAction).count()

    stats2 = seed_intake(catalog_db)
    q2 = catalog_db.query(IntakeQuestion).count()
    o2 = catalog_db.query(IntakeOption).count()
    a2 = catalog_db.query(IntakeOptionAction).count()

    assert (q1, o1, a1) == (q2, o2, a2)
    # Zweiter Lauf legt nichts Neues an.
    assert stats2["questions"] == 0
    assert stats2["options"] == 0
    assert stats2["actions"] == 0


def test_every_seeded_qb1_item_has_question(catalog_db):
    """Jedes QB1-1a-Item, für das Intake geseedet wurde, hat >= 1 Frage.

    Erwartet: alle 9 aktiven QB1-Items (QB1.1.1-3, QB1.2.1-4, QB1.3.1-2)
    tragen Intake-Fragen.
    """
    seed_intake(catalog_db)
    qb1_items = _active_qb1_1a_item_ids(catalog_db)
    # Sanity: die amtliche 2026.2-Struktur hat 9 QB1-Items.
    assert len(qb1_items) == 9

    for code, item_id in qb1_items.items():
        n = (
            catalog_db.query(IntakeQuestion)
            .filter(IntakeQuestion.item_id == item_id)
            .count()
        )
        assert n >= 1, f"QB1-Item {code} hat keine Intake-Frage"


def test_all_option_signals_valid(catalog_db):
    """Alle Options-Signale liegen in {stark, teil, offen, nz}."""
    seed_intake(catalog_db)
    options = catalog_db.query(IntakeOption).all()
    assert len(options) > 0
    assert _VALID_SIGNALS == {"stark", "teil", "offen", "nz"}
    for opt in options:
        assert opt.signal in _VALID_SIGNALS, f"Ungültiges Signal {opt.signal!r}"


def test_all_input_kinds_valid(catalog_db):
    """Alle Frage-input_kinds liegen in {single, multi, scale, freetext_struct}."""
    seed_intake(catalog_db)
    kinds = {q.input_kind for q in catalog_db.query(IntakeQuestion).all()}
    assert kinds <= {"single", "multi", "scale", "freetext_struct"}


def test_all_document_actions_reference_existing_templates(catalog_db):
    """Jede dokument-Aktion verweist auf eine existierende Template-ID."""
    seed_intake(catalog_db)
    doc_actions = (
        catalog_db.query(IntakeOptionAction)
        .filter(IntakeOptionAction.action_kind == "dokument")
        .all()
    )
    assert len(doc_actions) > 0
    for act in doc_actions:
        assert act.target in _VALID_TEMPLATE_IDS, (
            f"dokument-Target {act.target!r} fehlt in document_generator.REGISTRY"
        )


def test_no_clinical_scale_labels(catalog_db):
    """Experten-Review GO: KEINE klinischen Skalen in Options-Labels.

    QB1 prüft offenkundige Risiken ohne gesonderte Assessmentschritte —
    Braden/STRATIFY/MNA (u. ä.) dürfen nicht als Pflicht-Skala auftauchen.
    """
    import re

    seed_intake(catalog_db)
    forbidden = ("braden", "stratify", "mna", "morse", "norton", "must", "besd")
    # Wortgrenzen-genau: „must" darf NICHT im deutschen Wort „Muster" (z. B.
    # „Muster 62A" in QB3) anschlagen — geprüft wird der eigenständige Skalenname.
    patterns = {t: re.compile(rf"\b{t}\b", re.IGNORECASE) for t in forbidden}
    texts = []
    for opt in catalog_db.query(IntakeOption).all():
        texts.append(opt.label or "")
    for q in catalog_db.query(IntakeQuestion).all():
        texts.append(q.prompt or "")
        texts.append(q.help_text or "")
    for txt in texts:
        for term, pat in patterns.items():
            assert not pat.search(txt), f"Verbotener Skalen-Begriff {term!r} in: {txt!r}"


def test_skips_when_catalog_missing(db_session):
    """Ohne geseedeten Katalog werden alle Items übersprungen (kein Crash)."""
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        stats = seed_intake(db_session)
    assert stats["questions"] == 0
    assert stats["skipped_items"] > 0


def test_strict_raises_on_missing_catalog(db_session):
    """strict=True meldet fehlenden item_code als Fehler."""
    with pytest.raises(ValueError):
        seed_intake(db_session, strict=True)
