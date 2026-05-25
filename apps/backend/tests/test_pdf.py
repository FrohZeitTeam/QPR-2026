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
