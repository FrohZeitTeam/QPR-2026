# Testbetrieb — Runden-Log

| Datum | Runde | Level | Fokus | #neue Befunde | Top-Fund |
|---|---|---|---|---|---|
| 2026-05-23 | 1 | 1 | Visuelle PDF-/Frontend-Prüfung (1A Bergpflege, 1B Aktas) | 5 (2 sofort behoben) | PDF-Header-Zeichenüberlagerung (WeasyPrint flex) → behoben |
| 2026-05-24 | 2 | 1 | Onboarding & First-Run (5 Personas, 1a+1b) | 8 P1 + ~9 P2/P3 | Report-PDF-Heading „…Fortschritt%" ohne Zahl [×5, alle Tester] |
| 2026-05-24 | 3 | 2 | Readiness-Flow (QMB/Berater/Auditor, 1a+1b) | ~5 P1 + ~6 P2/P3 | Gesamtampel rot trotz QB1–3 grün + Score mischt ABCD/binär (Osei) |
| 2026-05-24 | 4 | 2 | Dokumente/Mappe-Qualität (QMB/Design/Power/1b/AKI) | 6 P1 + ~6 P2/P3 | Mappe nicht navigierbar (kein TOC-Seitenzahl/Bookmarks) + stiller Overwrite=Datenverlust |
| 2026-05-24 | 5 | 2 | Mobile/Barrierefreiheit/WCAG (+ Fragen-Design-Querschnitt) | ~7 P1 + viele P2/P3 | Readiness-Wizard mobil: QB3–5 hinter Viewport; WCAG-Ampelkontrast <4.5:1; alle 5 bestätigen Redesign-These |
| 2026-05-24 | 6 | 2 | Wettbewerbs-Benchmark (orgavision/MediFox/Vivendi/Vorlagenpaket/Markt) | ~5 P1 + ~6 P2/P3 | USP bestätigt (einziger MD-QPR-Standalone); Report-PDF leer ×9 = Top-Defekt; NPS 6.0 (Höchstwert) |
| 2026-05-24 | 7 | 3 | Neue Use-Cases (Tagespflege/Intensiv-WG/Hospiz/Träger/Verband) | strategisch | Report-PDF-Fix bestätigt; neue Segmente: Tagespflege(~3200)/Palliativ(~300)/AKI-Spezial/Träger-Tier/Verband-Mengenlizenz |
| 2026-05-24 | 8 | 4 | Emotion/Trust/Conversion (QMB/Berater/Power/skeptisch/Conversion, 1a) | 1 P0 ×5 + 2 P1 + ~8 P2/P3 | Geführte Bestandsaufnahme HTTP 500 auf Prod [×5] — Root Cause: deploy.yml rsync ohne migrations/+seed/ → Fix deployt (a9ceeeb); Redesign-Konzept einhellig gelobt |
