# QM/UX-Inhalts- & Logik-Audits

Agenten-gestützte Audits jenseits des visuellen PDF-Gates ([../pdf_qa/](../pdf_qa/)) — sie prüfen
**Inhalt, Logik, Verständlichkeit und Bedienbarkeit**, nicht nur das Aussehen.

| Report | Dimension |
|---|---|
| [_zusammenfassung.md](_zusammenfassung.md) | **Gesamt-Priorisierung** (hier starten) |
| [fachlich-konzepte.md](fachlich-konzepte.md) | Konzeptdokumente (QM-Handbuch, Gewaltschutz, Datenschutz, Risiko, SOP) gegen QPR-Richtlinie |
| [fachlich-spezialvorlagen.md](fachlich-spezialvorlagen.md) | AKI/pHKP-Tiefe + 1b-Abgrenzung |
| [frage-loesbarkeit.md](frage-loesbarkeit.md) | Hat jeder Prüfpunkt einen Schließ-Pfad? (98,2 % Abdeckung) |
| [scoring-konsistenz.md](scoring-konsistenz.md) | Score↔Ampel widerspruchsfrei? Plan↔Dashboard↔PDF |
| [verstaendlichkeit.md](verstaendlichkeit.md) | Lesbarkeit, Fachjargon, Glossar-Abdeckung |
| [ux-conversion.md](ux-conversion.md) | Wertklarheit, Time-to-Value, Pricing, Trust |
| [wcag-a11y.md](wcag-a11y.md) | WCAG 2.1 AA der Web-App |

## Reproduktion

Dokumenttexte aus den generierten PDFs ziehen (regenerierbar, gitignored unter `_doctext/`):
nach einem `pdf_qa/run_qa.py`-Lauf die `out/*.pdf` mit PyMuPDF (`page.get_text()`) extrahieren,
dann die Audit-Agenten je Dimension auf die Quellen ansetzen (Katalog-YAMLs, Services, Web-/
Marketing-Quellen, amtliche PDFs unter `../../PDFs/`).

**Wichtig:** Agenten gegen die **amtliche QPR-PDF** erden, nicht gegen `docs/qpr-fachgrundlagen.md`
— letztere hat die 1b-QB-Struktur falsch (siehe K1 in der Zusammenfassung).
