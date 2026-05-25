"""Regression-Tests für PDF-Rendering-Fixes.

Abdeckung:
  - #43  Mappe-Checkliste: 1b erhält keine 1a-klinischen Praxisnachweise
  - #44  Font/Farb-Split: kein Teal (#1A6B7A) mehr in readiness_pdf.py
  - #45  Mappe-TOC: langer Org-/Dokumentname wird gekürzt (kein Layout-Bruch)
  - #46  Mappe-TOC: kein Triple-Dash, korrekte Typ-Labels, kein Dev-Rohwert
  - #30  Readiness-Report: DISCLAIMER enthält „Bestandsaufnahme", nicht „Selbsteinschätzung"
  - #36  Readiness-Report: kein „Ihr Vorgehen"-Block bei entfällt/tnz-Items

Alle Tests laufen ohne WeasyPrint (nur ReportLab / reine Logik).
"""

from __future__ import annotations

import inspect
from datetime import date, datetime
from types import SimpleNamespace


# ─────────────────────────────────────────────────────────────────────────────
# Hilfsfunktionen
# ─────────────────────────────────────────────────────────────────────────────

def _doc(**kw):
    """Minimal-Dokument-Stub für Mappe-Tests."""
    defaults = dict(
        id=1,
        qb_key="QB5",
        doc_type="sonstiges",
        title="Testdokument",
        original_filename="test.pdf",
        generator_template_id=None,
        slot_key=None,
        status="freigegeben",
        valid_from=None,
        valid_until=None,
        created_at=datetime(2026, 1, 1),
        type_label=None,
    )
    defaults.update(kw)
    return SimpleNamespace(**defaults)


# ─────────────────────────────────────────────────────────────────────────────
# #43 — 1b-Checkliste: keine 1a-klinischen Praxisnachweise
# ─────────────────────────────────────────────────────────────────────────────

class TestChecklistPraxisnachweise1b:
    """#43: 1b-Checkliste darf keine 1a-exklusiven Inhalte zeigen."""

    def _get_all_1b_items(self):
        from app.services.pruefungsmappe_service import _praxisnachweise_for, _EXPECTED_QBS
        items = []
        for qb in _EXPECTED_QBS["1b"]:
            items.extend(_praxisnachweise_for(qb, "1b"))
        return items

    def test_1b_no_risikoassessment_dekubitus(self):
        """1b-Checkliste enthält keine Dekubitus-/Wundrisikoassessment-Zeile."""
        all_items = self._get_all_1b_items()
        combined = " ".join(all_items).lower()
        assert "dekubitus" not in combined, (
            f"1b-Checkliste enthält 'Dekubitus' — 1a-Kontamination: {all_items}"
        )

    def test_1b_no_fem_dokumentation(self):
        """1b-Checkliste enthält keine FEM-Dokumentation (1a-only)."""
        all_items = self._get_all_1b_items()
        combined = " ".join(all_items).lower()
        assert "fem" not in combined, (
            f"1b-Checkliste enthält 'FEM' — 1a-Kontamination: {all_items}"
        )

    def test_1b_no_medikamentenplan(self):
        """1b: keine Medikamentenpläne (QB3 ärztl. Maßnahmen existiert in 1b nicht)."""
        all_items = self._get_all_1b_items()
        combined = " ".join(all_items).lower()
        assert "medikament" not in combined, (
            f"1b-Checkliste enthält 'Medikament' — QB3-1a-Kontamination: {all_items}"
        )

    def test_1b_no_wunddokumentation(self):
        """1b: keine Wunddokumentation (ärztlich → nur 1a)."""
        all_items = self._get_all_1b_items()
        combined = " ".join(all_items).lower()
        assert "wund" not in combined, (
            f"1b-Checkliste enthält 'Wund' — 1a-Kontamination: {all_items}"
        )

    def test_1b_qb3_contains_hygiene_and_qm(self):
        """1b-QB3 enthält QM/Hygiene-Inhalte (einrichtungsbezogen)."""
        from app.services.pruefungsmappe_service import _praxisnachweise_for
        items = _praxisnachweise_for("QB3", "1b")
        assert len(items) > 0, "1b-QB3-Checkliste ist leer"
        combined = " ".join(items).lower()
        # Mindestens eines dieser Schlüsselwörter muss vorkommen:
        relevant = any(kw in combined for kw in ["hygiene", "qualität", "fortbildung", "audit", "personal"])
        assert relevant, f"1b-QB3-Checkliste enthält keine QM/Hygiene-Inhalte: {items}"

    def test_1b_qb1_contains_betreuungsplanung(self):
        """1b-QB1 enthält Betreuungsplanung (keine PESR-Pflegeplanung)."""
        from app.services.pruefungsmappe_service import _praxisnachweise_for
        items = _praxisnachweise_for("QB1", "1b")
        combined = " ".join(items).lower()
        assert "betreuung" in combined, f"1b-QB1 enthält keine Betreuungsplanung: {items}"
        assert "pesr" not in combined, f"1b-QB1 enthält PESR (1a-Format): {items}"

    def test_1b_no_aerztliche_inhalte(self):
        """1b-Checkliste enthält keine ärztlichen Leistungsnachweise."""
        all_items = self._get_all_1b_items()
        combined = " ".join(all_items).lower()
        assert "ärztl" not in combined and "behandlungspflege" not in combined, (
            f"1b-Checkliste enthält ärztliche Inhalte: {all_items}"
        )

    def test_1a_still_has_clinical_items(self):
        """1a-Checkliste enthält weiterhin klinische Nachweise (Regression)."""
        from app.services.pruefungsmappe_service import _praxisnachweise_for
        items_qb1 = _praxisnachweise_for("QB1", "1a")
        combined = " ".join(items_qb1).lower()
        assert "dekubitus" in combined or "risikoassessment" in combined.replace("ä", "a"), (
            f"1a-QB1-Checkliste verlor klinische Inhalte (Regression): {items_qb1}"
        )

    def test_1a_qb4_has_fem(self):
        """1a-QB4-Checkliste enthält weiterhin FEM (Regression)."""
        from app.services.pruefungsmappe_service import _praxisnachweise_for
        items = _praxisnachweise_for("QB4", "1a")
        combined = " ".join(items).lower()
        assert "fem" in combined, f"1a-QB4 verlor FEM (Regression): {items}"


# ─────────────────────────────────────────────────────────────────────────────
# #45 / #46 — Hilfsfunktionen _truncate_label, _fmt_validity, _DOC_TYPE_LABELS
# ─────────────────────────────────────────────────────────────────────────────

class TestTruncateLabel:
    """#45: _truncate_label kürzt lange Texte auf max_chars."""

    def test_short_text_unchanged(self):
        from app.services.pruefungsmappe_service import _truncate_label
        assert _truncate_label("Hygieneplan", 45) == "Hygieneplan"

    def test_long_text_truncated(self):
        from app.services.pruefungsmappe_service import _truncate_label
        long = "Pflege-/Betreuungsanamnese inkl. ausführlichem Biographiebogen"
        result = _truncate_label(long, 45)
        assert len(result) <= 45
        assert result.endswith("…")

    def test_exactly_max_chars_unchanged(self):
        from app.services.pruefungsmappe_service import _truncate_label
        text = "A" * 45
        assert _truncate_label(text, 45) == text

    def test_over_max_chars_truncated(self):
        from app.services.pruefungsmappe_service import _truncate_label
        text = "A" * 46
        result = _truncate_label(text, 45)
        assert len(result) == 45
        assert result.endswith("…")


class TestFmtValidity:
    """#46: _fmt_validity vermeidet Triple-Dash und leere Blocks."""

    def test_both_none_returns_empty(self):
        from app.services.pruefungsmappe_service import _fmt_validity
        assert _fmt_validity(None, None) == ""

    def test_both_dates_present(self):
        from app.services.pruefungsmappe_service import _fmt_validity
        result = _fmt_validity(date(2026, 1, 1), date(2026, 12, 31))
        assert "gültig:" in result
        assert "01.01.2026" in result
        assert "31.12.2026" in result
        # Kein doppelter Dash
        assert "– –" not in result

    def test_only_valid_from(self):
        from app.services.pruefungsmappe_service import _fmt_validity
        result = _fmt_validity(date(2026, 1, 1), None)
        assert result != ""
        assert "01.01.2026" in result
        # Kein Dash für fehlendes Datum
        assert " – " not in result or result.count("–") == 0

    def test_only_valid_until(self):
        from app.services.pruefungsmappe_service import _fmt_validity
        result = _fmt_validity(None, date(2026, 12, 31))
        assert result != ""
        assert "31.12.2026" in result

    def test_no_triple_dash(self):
        """Kernregression für #46: kein '– – –' in der Ausgabe."""
        from app.services.pruefungsmappe_service import _fmt_validity
        result = _fmt_validity(None, None)
        assert "–" not in result, f"Leeres _fmt_validity enthält Dash: '{result}'"


class TestDocTypeLabels:
    """#46: _DOC_TYPE_LABELS gibt für alle bekannten Typen lesbare Labels."""

    def test_known_types_have_readable_labels(self):
        from app.services.pruefungsmappe_service import _DOC_TYPE_LABELS
        for key, label in _DOC_TYPE_LABELS.items():
            # Label darf kein Rohwert mit Underscore sein
            assert "_" not in label, (
                f"Rohwert in _DOC_TYPE_LABELS['{key}']: '{label}'"
            )
            assert label.strip() != "", f"Leeres Label für '{key}'"

    def test_sonstiges_not_formular_nachweis_slash(self):
        """'sonstiges' → 'Dokument' (nicht 'Formular / Nachweis' — war als Gewaltschutzkonzept-Label falsch)."""
        from app.services.pruefungsmappe_service import _DOC_TYPE_LABELS
        label = _DOC_TYPE_LABELS.get("sonstiges", "")
        # Kein Schrägstrich-Kombilabel für 'sonstiges' (war irreführend als Type für Konzepte)
        assert "/" not in label or label.count("/") == 0, (
            f"'sonstiges' sollte ein eindeutiges Label haben, nicht '{label}'"
        )

    def test_qm_handbuch_label(self):
        from app.services.pruefungsmappe_service import _DOC_TYPE_LABELS
        assert _DOC_TYPE_LABELS["qm_handbuch"] == "QM-Handbuch"

    def test_hygieneplan_label(self):
        from app.services.pruefungsmappe_service import _DOC_TYPE_LABELS
        assert _DOC_TYPE_LABELS["hygieneplan"] == "Hygiene / Plan"


# ─────────────────────────────────────────────────────────────────────────────
# #30 — DISCLAIMER-Text
# ─────────────────────────────────────────────────────────────────────────────

class TestDisclaimer:
    """#30: DISCLAIMER enthält 'Bestandsaufnahme', nicht 'Selbsteinschätzung'."""

    def test_disclaimer_no_selbsteinschaetzung(self):
        from app.services.readiness_pdf import DISCLAIMER
        assert "Selbsteinschätzung" not in DISCLAIMER, (
            f"DISCLAIMER enthält noch 'Selbsteinschätzung': {DISCLAIMER!r}"
        )

    def test_disclaimer_has_bestandsaufnahme(self):
        from app.services.readiness_pdf import DISCLAIMER
        assert "Bestandsaufnahme" in DISCLAIMER, (
            f"DISCLAIMER enthält nicht 'Bestandsaufnahme': {DISCLAIMER!r}"
        )

    def test_disclaimer_no_md_bewertung_removed(self):
        """MD-Bewertungs-Hinweis bleibt erhalten (wichtiger Compliance-Text)."""
        from app.services.readiness_pdf import DISCLAIMER
        assert "MD-Bewertung" in DISCLAIMER or "Medizinische" in DISCLAIMER, (
            f"DISCLAIMER verlor MD-Bewertungs-Hinweis: {DISCLAIMER!r}"
        )

    def test_disclaimer_mentions_vorbereitungsstand(self):
        """Report dokumentiert Vorbereitungsstand."""
        from app.services.readiness_pdf import DISCLAIMER
        assert "Vorbereitungsstand" in DISCLAIMER, (
            f"DISCLAIMER verlor 'Vorbereitungsstand': {DISCLAIMER!r}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# #44 — kein Teal (#1A6B7A) in readiness_pdf.py
# ─────────────────────────────────────────────────────────────────────────────

class TestNoTealColor:
    """#44: readiness_pdf.py verwendet kein Teal-Hex mehr als primäre Akzentfarbe."""

    def test_no_teal_hex_in_source(self):
        import importlib.util, pathlib
        src = pathlib.Path(
            importlib.util.find_spec("app.services.readiness_pdf").origin
        ).read_text()
        # #1A6B7A ist die Teal-Farbe, die den Brand-Split verursacht hat.
        assert "#1A6B7A" not in src.upper().replace(" ", ""), (
            "readiness_pdf.py enthält noch den Teal-Hex #1A6B7A"
        )


# ─────────────────────────────────────────────────────────────────────────────
# #36 — „Ihr Vorgehen" bei entfällt/tnz unterdrücken
# ─────────────────────────────────────────────────────────────────────────────

class TestSkipNoteStatusesConstant:
    """#36: Die Skip-Konstante in build_report_pdf schließt entfaellt + tnz ein."""

    def test_skip_statuses_defined_in_source(self):
        """Die Skip-Status-Menge ist im Quellcode definiert und enthält entfaellt + tnz."""
        import importlib.util, pathlib
        src = pathlib.Path(
            importlib.util.find_spec("app.services.readiness_pdf").origin
        ).read_text()
        assert "_SKIP_NOTE_STATUSES" in src, (
            "readiness_pdf.py definiert _SKIP_NOTE_STATUSES nicht"
        )
        assert '"entfaellt"' in src or "'entfaellt'" in src, (
            "entfaellt fehlt in _SKIP_NOTE_STATUSES"
        )
        assert '"tnz"' in src or "'tnz'" in src, (
            "tnz fehlt in _SKIP_NOTE_STATUSES"
        )

    def test_normalize_entfaellt_status(self):
        """_normalize_for_display liefert 'entfaellt' für entfällt-Status-Varianten."""
        from app.services.readiness_pdf import _normalize_for_display
        # 'nicht_zutreffend' → je nach Typ unterschiedlich
        assert _normalize_for_display("nicht_zutreffend", "ABCD") == "entfaellt"
        assert _normalize_for_display("nicht_zutreffend", "binaer") == "tnz"

    def test_normalize_none_is_offen(self):
        """None-Status → 'offen' (kein Skip)."""
        from app.services.readiness_pdf import _normalize_for_display
        assert _normalize_for_display(None, "ABCD") == "offen"

    def test_skip_statuses_cover_entfaellt_variants(self):
        """entfaellt und nicht_zutreffend (ABCD) landen beide im Skip-Set."""
        from app.services.readiness_pdf import _normalize_for_display
        # Beide Wege → entfaellt → würden geskippt
        skip = {"entfaellt", "tnz", "nicht_zutreffend"}
        assert _normalize_for_display("entfaellt", "ABCD") in skip
        assert _normalize_for_display("nicht_zutreffend", "ABCD") in skip
        assert _normalize_for_display("tnz", "binaer") in skip


# ─────────────────────────────────────────────────────────────────────────────
# ReportLab-Smoke: Cover-PDF kann gebaut werden (ohne DB, ohne WeasyPrint)
# ─────────────────────────────────────────────────────────────────────────────

class TestCoverPdfSmoke:
    """Smoke-Test: _build_cover_pdf und _build_checklist_pdf laufen durch."""

    def test_build_cover_pdf_minimal(self):
        """Deckblatt-PDF entsteht ohne Exception (keine Dokumente)."""
        from app.services.pruefungsmappe_service import _build_cover_pdf
        pdf = _build_cover_pdf("Test-Dienst GmbH", "1a", [], None)
        assert pdf[:5] == b"%PDF-", "Ausgabe ist kein gültiger PDF-Header"

    def test_build_cover_pdf_1b_no_crash(self):
        """Deckblatt-PDF für 1b entsteht ohne Exception."""
        from app.services.pruefungsmappe_service import _build_cover_pdf
        pdf = _build_cover_pdf("Betreuungsdienst Muster", "1b", [], None)
        assert pdf[:5] == b"%PDF-"

    def test_build_cover_pdf_long_org_name(self):
        """#45: sehr langer Org-Name (>55 Zeichen) führt nicht zu Exception."""
        from app.services.pruefungsmappe_service import _build_cover_pdf
        long_name = "Ambulanter Pflege- und Betreuungsdienst Froehlich Dienste GmbH & Co. KG"
        pdf = _build_cover_pdf(long_name, "1a", [], None)
        assert pdf[:5] == b"%PDF-"

    def test_build_cover_pdf_with_doc_no_dates(self):
        """#46: Dokument ohne Gültigkeitsdaten führt nicht zu Triple-Dash im PDF."""
        import io
        from pypdf import PdfReader
        from app.services.pruefungsmappe_service import _build_cover_pdf
        doc = _doc(id=1, title="Hygieneplan 2026", doc_type="hygieneplan",
                   valid_from=None, valid_until=None)
        pdf = _build_cover_pdf("Testdienst", "1a", [doc], None)
        assert pdf[:5] == b"%PDF-"
        # Extrahiere lesbaren Text und prüfe auf Triple-Dash
        reader = PdfReader(io.BytesIO(pdf))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "– – –" not in text, (
            f"Triple-Dash '– – –' im Cover-PDF gefunden (Datum-Rendering-Bug):\n{text[:400]}"
        )

    def test_build_checklist_1b_no_crash(self):
        """Checkliste für 1b entsteht ohne Exception."""
        from app.services.pruefungsmappe_service import _build_checklist_pdf
        pdf = _build_checklist_pdf("1b", [])
        assert pdf[:5] == b"%PDF-"

    def test_build_checklist_1a_no_crash(self):
        """Checkliste für 1a entsteht ohne Exception."""
        from app.services.pruefungsmappe_service import _build_checklist_pdf
        pdf = _build_checklist_pdf("1a", [])
        assert pdf[:5] == b"%PDF-"

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        """Extrahiert Text aus PDF mit pypdf (für komprimierte ReportLab-PDFs)."""
        import io
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    def test_build_checklist_1b_has_betreuung_content(self):
        """#43: 1b-Checkliste-PDF enthält 'Betreuung' (nicht nur 1a-Klinisches)."""
        from app.services.pruefungsmappe_service import _build_checklist_pdf
        pdf = _build_checklist_pdf("1b", [])
        text = self._extract_pdf_text(pdf)
        assert "Betreuung" in text or "betreuung" in text.lower(), (
            f"1b-Checkliste enthält keinen 'Betreuung'-Text. Extrahiert:\n{text[:400]}"
        )

    def test_build_checklist_1b_no_dekubitus(self):
        """#43: 1b-Checkliste-PDF enthält nicht 'Dekubitus'."""
        from app.services.pruefungsmappe_service import _build_checklist_pdf
        pdf = _build_checklist_pdf("1b", [])
        text = self._extract_pdf_text(pdf)
        assert "Dekubitus" not in text, (
            f"1b-Checkliste enthält 'Dekubitus' — 1a-Kontamination im PDF:\n{text[:400]}"
        )

    def test_cover_pdf_doc_type_label_readable(self):
        """#46: TOC-Einträge zeigen lesbares Typ-Label (kein Rohwert mit _)."""
        import io
        from pypdf import PdfReader
        from app.services.pruefungsmappe_service import _build_cover_pdf
        doc = _doc(id=2, title="Gewaltschutzkonzept", doc_type="sonstiges",
                   valid_from=None, valid_until=None)
        pdf = _build_cover_pdf("Testdienst", "1a", [doc], None)
        reader = PdfReader(io.BytesIO(pdf))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "[sonstiges]" not in text, (
            f"Rohwert '[sonstiges]' im TOC-Eintrag — Label-Mapping fehlt:\n{text[:400]}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# P6a — Vollständigkeits-Deckblatt
# ─────────────────────────────────────────────────────────────────────────────

class TestCoverageDeckelblatt:
    """P6a: Deckblatt zeigt Coverage-Zahlen aus compute_coverage (kein Falsch-grün)."""

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        import io
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    def test_cover_shows_coverage_numbers_consistent_with_api(self):
        """P6a-Kern: Coverage-% im PDF == compute_coverage-Output (API-Konsistenz).

        Eine Org mit 0 Dokumenten → Coverage = 0 %. Das PDF muss '0 %' enthalten
        und darf nicht '100 %' (Falsch-grün) zeigen.
        """
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage

        cov = compute_coverage("1a", [], date.today())
        pdf = _build_cover_pdf("Testdienst", "1a", [], None, coverage=cov, slots=[])
        text = self._extract_pdf_text(pdf)

        pct = cov["overall"]["coverage_percent"]
        req = cov["overall"]["slots_required"]
        ful = cov["overall"]["slots_fulfilled"]
        assert str(pct) in text, (
            f"Coverage-% ({pct}) nicht im Deckblatt-Text.\nExtrahiert:\n{text[:600]}"
        )
        assert "0" in text  # frisch = 0 %
        # Falsch-grün: bei 0 Docs darf kein '100 %' stehen
        assert "100 %" not in text, (
            "Falsch-grün: Deckblatt zeigt '100 %' ohne Dokumente!"
        )

    def test_cover_shows_per_qb_coverage_1a(self):
        """P6a: QB-Tabelle enthält alle QB1–QB5 für Prüfteil 1a."""
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        cov = compute_coverage("1a", [], date.today())
        slots = compute_slots("1a", [], date.today())
        pdf = _build_cover_pdf("Testdienst", "1a", [], None, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        for qb in ["QB1", "QB2", "QB3", "QB4", "QB5"]:
            assert qb in text, (
                f"QB {qb} fehlt im Deckblatt-Text:\n{text[:600]}"
            )

    def test_cover_shows_per_qb_coverage_1b(self):
        """P6a: 1b-Deckblatt zeigt QB1/QB2/QB3 (nicht QB4/QB5)."""
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        cov = compute_coverage("1b", [], date.today())
        slots = compute_slots("1b", [], date.today())
        pdf = _build_cover_pdf("Testdienst 1b", "1b", [], None, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        for qb in ["QB1", "QB2", "QB3"]:
            assert qb in text, f"QB {qb} fehlt im 1b-Deckblatt:\n{text[:600]}"

    def test_cover_falschgruen_only_drafts_zero_green(self):
        """P6a Falsch-grün-Gate: Org mit nur Entwürfen → grüne Garantie-Zahl bleibt 0.

        Szenario: ein Hygieneplan-Entwurf (released_at=None) →
        slots_fulfilled == 0, draft_coverage > 0.
        Das Deckblatt muss 'Freigegeben: 0' zeigen, nicht '1'.
        """
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        docs = [_doc(
            id=10, slot_key="qb5.hygieneplan",
            generator_template_id="hygieneplan",
            released_at=None,  # Entwurf — nicht freigegeben
        )]
        cov = compute_coverage("1a", docs, date.today())
        slots = compute_slots("1a", docs, date.today())

        assert cov["overall"]["slots_fulfilled"] == 0, "Test-Vorbedingung: Entwurf zählt nicht als erfüllt"
        assert cov["overall"]["slots_in_progress"] >= 1

        pdf = _build_cover_pdf("Testdienst", "1a", docs, None, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        # "Freigegeben: 0 / N" muss im Text stehen
        assert "Freigegeben: 0" in text, (
            f"Falsch-grün: Entwurf wurde als freigegeben gezählt!\n{text[:800]}"
        )

    def test_cover_disclaimer_selbstvorbereitung(self):
        """P6a Gate: Deckblatt enthält 'Selbstvorbereitung' (kein 'amtlich vollständig')."""
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        cov = compute_coverage("1a", [], date.today())
        slots = compute_slots("1a", [], date.today())
        pdf = _build_cover_pdf("Testdienst", "1a", [], None, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        assert "Selbstvorbereitung" in text, (
            f"Disclaimer 'Selbstvorbereitung' fehlt im Deckblatt:\n{text[:600]}"
        )
        # Strikter Check: keine positive Vollständigkeitsaussage ohne Verneinung.
        # Erlaubt: "KEINE amtliche Vollständigkeitserklärung" (Disclaimer).
        # Verboten: "ist amtlich vollständig" o. ä. positive Behauptung.
        low = text.lower()
        # "keine amtliche vollständigkeit..." ist der gewollte Disclaimer — OK.
        # Wir prüfen, dass kein positiver Satz wie "ist amtlich vollständig" vorkommt.
        assert "ist amtlich vollständig" not in low and "gilt als amtlich" not in low, (
            f"Deckblatt enthält positive amtliche Vollständigkeitsbehauptung!\n{text[:600]}"
        )

    def test_cover_lueckenliste_shows_empty_slots(self):
        """P6a: Lückenliste zeigt leere Pflicht-Slots als 'FEHLT'."""
        from datetime import date
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        cov = compute_coverage("1a", [], date.today())
        slots = compute_slots("1a", [], date.today())
        pdf = _build_cover_pdf("Testdienst", "1a", [], None, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        # Bei leerer Org: mind. ein FEHLT in der Lückenliste
        assert "FEHLT" in text, (
            f"Lückenliste zeigt keine 'FEHLT'-Einträge für leere Slots:\n{text[:800]}"
        )

    def test_cover_no_ik_platzhalter_d8_when_ik_present(self):
        """D8: kein IK-Platzhalter sichtbar, wenn IK-Daten vorhanden."""
        from datetime import date
        from types import SimpleNamespace
        from app.services.pruefungsmappe_service import _build_cover_pdf
        from app.services.mappe_slots import compute_coverage, compute_slots

        org = SimpleNamespace(
            ik_number="123456789",
            street="Musterstraße 1",
            postal_code="12345",
            city="Musterstadt",
        )
        cov = compute_coverage("1a", [], date.today())
        slots = compute_slots("1a", [], date.today())
        pdf = _build_cover_pdf("Testdienst", "1a", [], None, org=org, coverage=cov, slots=slots)
        text = self._extract_pdf_text(pdf)

        assert "bitte im Org-Profil eintragen" not in text, (
            f"D8: IK-Platzhalter sichtbar obwohl IK-Daten gesetzt:\n{text[:600]}"
        )
        assert "123456789" in text


# ─────────────────────────────────────────────────────────────────────────────
# P6b — Item→Beleg-Index
# ─────────────────────────────────────────────────────────────────────────────

class TestItemIndex:
    """P6b: build_item_index Invertierung, QPR-Sortierung, CSV, PDF."""

    def test_item_index_all_items_in_qpr_sort_order(self):
        """P6b: build_item_index liefert alle item_codes des Prüfteils in QPR-Sortierung.

        QPR-Sortierung: QB1.1.1 < QB1.2.1 < QB1.10.1 (numerisch, nicht lexikografisch).
        """
        from datetime import date
        from app.services.pruefungsmappe_service import build_item_index

        index = build_item_index("1a", [], date.today())
        codes = [e["item_code"] for e in index]

        # Alle Codes vorhanden (mind. die Kern-Items aus mappe_slots)
        assert len(codes) > 0, "Index ist leer"

        # Prüfe QPR-Sortierung: QB1.2.x muss vor QB1.10.x kommen (num, nicht lex)
        # Finde die ersten QB1.2.x und QB1.10.x falls vorhanden
        qb1_2 = next((i for i, c in enumerate(codes) if c.startswith("QB1.2.")), None)
        qb1_10 = next((i for i, c in enumerate(codes) if c.startswith("QB1.10.")), None)
        if qb1_2 is not None and qb1_10 is not None:
            assert qb1_2 < qb1_10, (
                f"Lexikografische statt numerischer Sort: QB1.10.x (idx {qb1_10}) vor QB1.2.x (idx {qb1_2})"
            )

        # Keine Duplikate
        assert len(codes) == len(set(codes)), f"Doppelte item_codes im Index: {[c for c in codes if codes.count(c) > 1]}"

    def test_item_index_no_beleg_explicit(self):
        """P6b: Items ohne Beleg erscheinen explizit mit leerer documents-Liste."""
        from datetime import date
        from app.services.pruefungsmappe_service import build_item_index

        index = build_item_index("1a", [], date.today())
        no_beleg = [e for e in index if not e["documents"]]
        assert len(no_beleg) > 0, (
            "Keine Items ohne Beleg — leere Org sollte alle Items ohne Beleg liefern"
        )

    def test_item_index_with_doc_links_to_correct_start_page(self):
        """P6b: Beleg mit doc_start_pages zeigt korrekte Startseite."""
        from datetime import date
        from app.services.pruefungsmappe_service import build_item_index

        doc = _doc(
            id=42,
            slot_key="qb5.hygieneplan",
            released_at=datetime(2026, 1, 1),
            valid_until=None,
        )
        doc_start_pages = {42: 7}
        index = build_item_index("1a", [doc], date.today(), doc_start_pages=doc_start_pages)

        # Suche nach QB5.4.1 (item_code des Hygieneplan-Slots)
        hy_entries = [e for e in index if "qb5.hygieneplan" in e.get("slot_key", "")]
        assert hy_entries, "Kein Eintrag für hygieneplan-Slot im Index"

        for entry in hy_entries:
            if entry["documents"]:
                for d in entry["documents"]:
                    if d["id"] == 42:
                        assert d["start_page"] == 7, (
                            f"Startseite falsch: erwartet 7, erhalten {d['start_page']}"
                        )

    def test_item_index_csv_matches_pdf_index(self):
        """P6b: item_index.csv ist deckungsgleich mit dem Index-Inhalt (gleiche item_codes)."""
        from datetime import date
        from app.services.pruefungsmappe_service import build_item_index, build_item_index_csv

        index = build_item_index("1a", [], date.today())
        csv_bytes = build_item_index_csv("1a", [], date.today())

        # CSV-Codes extrahieren (Spalte 0, ohne Header-Zeile)
        csv_text = csv_bytes.decode("utf-8-sig")  # BOM entfernen
        lines = csv_text.strip().split("\n")
        header = lines[0]
        assert "Item-Code" in header, f"CSV-Header fehlt: {header}"

        csv_codes = {line.split(";")[0] for line in lines[1:] if line.strip()}
        index_codes = {e["item_code"] for e in index}

        assert csv_codes == index_codes, (
            f"CSV-Codes != Index-Codes.\n"
            f"Nur in CSV: {csv_codes - index_codes}\n"
            f"Nur im Index: {index_codes - csv_codes}"
        )

    def test_item_index_csv_no_beleg_row(self):
        """P6b: CSV zeigt '— kein Beleg hinterlegt' für Items ohne Beleg."""
        from datetime import date
        from app.services.pruefungsmappe_service import build_item_index_csv

        csv_bytes = build_item_index_csv("1a", [], date.today())
        csv_text = csv_bytes.decode("utf-8-sig")
        assert "kein Beleg hinterlegt" in csv_text, (
            "CSV zeigt keine 'kein Beleg hinterlegt'-Einträge für leere Org"
        )

    def test_item_index_pdf_builds_without_error(self):
        """P6b: _build_item_index_pdf läuft für 1a und 1b ohne Exception durch."""
        from datetime import date
        from app.services.pruefungsmappe_service import _build_item_index_pdf

        pdf_1a = _build_item_index_pdf("1a", [], date.today())
        assert pdf_1a[:5] == b"%PDF-", "1a Item-Index-PDF hat keinen gültigen PDF-Header"

        pdf_1b = _build_item_index_pdf("1b", [], date.today())
        assert pdf_1b[:5] == b"%PDF-", "1b Item-Index-PDF hat keinen gültigen PDF-Header"

    def test_item_index_pdf_contains_no_beleg_text(self):
        """P6b: Item-Index-PDF enthält 'kein Beleg hinterlegt' für leere Org."""
        import io
        from datetime import date
        from pypdf import PdfReader
        from app.services.pruefungsmappe_service import _build_item_index_pdf

        pdf = _build_item_index_pdf("1a", [], date.today())
        reader = PdfReader(io.BytesIO(pdf))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "kein Beleg hinterlegt" in text, (
            f"Item-Index-PDF zeigt 'kein Beleg hinterlegt' nicht:\n{text[:600]}"
        )

    def test_qpr_sort_key_numeric_not_lexicographic(self):
        """P6b: _qpr_sort_key sortiert numerisch (QB1.10.1 > QB1.2.1)."""
        from app.services.pruefungsmappe_service import _qpr_sort_key

        assert _qpr_sort_key("QB1.2.1") < _qpr_sort_key("QB1.10.1"), (
            "Lexikografisch statt numerisch: QB1.10.1 sollte > QB1.2.1 sein"
        )
        assert _qpr_sort_key("QB1.1.1") < _qpr_sort_key("QB1.1.2"), (
            "QB1.1.1 sollte < QB1.1.2 sein"
        )
        assert _qpr_sort_key("QB1.1.1") < _qpr_sort_key("QB2.1.1"), (
            "QB1 sollte < QB2 sein"
        )

    def test_zip_contains_item_index_csv(self):
        """P6b: build_mappe_zip enthält '00_item_index.csv'."""
        import io
        import zipfile
        from datetime import date
        from unittest.mock import MagicMock, patch
        from app.services.pruefungsmappe_service import build_mappe_zip

        mock_db = MagicMock()
        # Kein DB-Dokument → leere Liste
        with patch("app.services.pruefungsmappe_service._collect_docs", return_value=[]):
            zip_bytes = build_mappe_zip(mock_db, 1, pruefteil="1a", org_name="Test")

        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
        names = zf.namelist()
        assert "00_item_index.csv" in names, (
            f"item_index.csv fehlt im ZIP. Enthaltene Dateien: {names}"
        )
        assert "00_Pruefer_Item_Index.pdf" in names, (
            f"Pruefer_Item_Index.pdf fehlt im ZIP. Enthaltene Dateien: {names}"
        )
