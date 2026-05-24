# QPR-2026 — Testbetrieb-Wissensbasis (lebendes Dokument)

> Zentrale Wissensbasis des kontinuierlichen Testuser-Betriebs. Jede Testrunde
> liest dieses Dokument, vermeidet bereits bekannte/behobene Befunde, geht tiefer
> und sucht NEUES. Wird nach jeder Runde konsolidiert (kompakt halten, keine
> Dubletten). Ziel: QPR-2026 bis zum Produktions-Launch kontinuierlich verbessern.

## Steuerung
- **Runde:** 1 abgeschlossen (2 Design-Tester, visuelle Prüfung) → nächste Runde: 2 (Squads à 5 Tester, stündlich)
- **Sophistication-Level:** 1  (steigt alle 3 Runden um 1)
- **Kohortengröße:** 5 Tester/Runde · **Kadenz:** stündlich (selbst-erneuernder Cron)
- **Squad-Rotation (nächste Runde = Index 1):** 1 Onboarding&First-Run · 2 Readiness-Flow · 3 Dokumente/Mappe-Qualität · 4 Mobile/Responsive&Barrierefreiheit(WCAG) · 5 Wettbewerbs-Benchmark · 6 Neue Use-Cases/Marktsegmente · 7 Emotion/Trust/Conversion · 8 Performance/Robustheit
- **Nächster Squad-Index:** 1

## HEART-Bewertungsrubrik (jeder Tester vergibt 1–5)
`happiness` · `usability` (Nielsen) · `simplicity` · `aesthetics` (Vertrauen) · `task_success`. Plus `would_recommend` (0–10), `worth_80eur` (ja/nein). → docs/persona-tests/_metrics.md (Trend je Runde).

## Triage-Konvention
Schweregrad P0 (Blocker) / P1 (wichtig) / P2 (sollte) / P3 (nice). Jeder Fund trägt `[×N]` = Häufigkeit (= Priorität).

## Persona-Eskalation je Level
- **Level 1–3:** normale Inhaber:innen / Pflegekräfte, unterschiedlich digital-affin.
- **Level 4–6:** QMB / Power-User / Berater:innen — fachliche Tiefe, Effizienz.
- **Level 7–9:** UX-/Design-Expert:innen + Wettbewerbsvergleich (orgavision, MediFox, Vorlagenpakete).
- **Level 10+:** Barrierefreiheit (WCAG), Mobile/Tablet, Edge-Cases, neue Marktsegmente & Use-Cases (z. B. Tagespflege, Intensiv-WGs, Hospizdienste, Verbände/Genossenschaften).

## Abgedeckte Bereiche (bisher)
Onboarding, Readiness-Check (1a/1b), Dokumentengenerator, Prüfungsmappe (ZIP/PDF),
Konto/Organisation, Mitarbeiter, AKI/pHKP-Spezialfälle. — Tiefer zu prüfen:
Mobile/Tablet-Ansicht, Barrierefreiheit, Emotion/Vertrauen, Wettbewerbsvergleich,
neue Use-Cases.

## Bekannte Befunde (Status: ✅ behoben / ⬜ offen)

### Behoben (NICHT erneut melden)
- ✅ KI-Konzept-Vorlagen lieferten „nicht verfügbar"/leer → vollwertiger statischer Fallback.
- ✅ Lückenliste durch AKI/pHKP aufgebläht → Leistungsfilter (Konto-Toggle), QB3.2/3.3 nur wenn angeboten.
- ✅ 1b-Onboarding-Text falsch („Nachtdienst") → korrekt (Betreuungsdienst §36); Feldlabels neutral.
- ✅ `[?]`-Redaktions-Platzhalter im Katalog → bereinigt.
- ✅ Fachsprache ohne Erklärung → Glossar-Tooltips an den Fragen.
- ✅ „blanke Formulare" → Erwartungslenkung („Gerüst befüllen") in Erzeugen-Meldungen.
- ✅ Token-Ablauf bei aktiver Nutzung → Silent-Refresh.
- ✅ Abmelden oben rechts; Logo-Upload; Gesamtmappe-PDF; jede Frage einzeln gemappt.
- ✅ (R1, visuell) PDF-Header: Name-/Adresszeile überlagerten sich (WeasyPrint flex-column-Bug) → Block-Layout.
- ✅ (R1, visuell) PDF-Fußzeile: „Seite X von Y" brach senkrecht um (`width:100%` links quetschte Margin-Boxen) → ausgewogene Drittel + `nowrap`.

### Offen (P2-Backlog — Tester dürfen Belege/Details/Priorität schärfen, nicht nur wiederholen)
- ⬜ Kein Multi-Standort/Gruppen-Tier (Trägerebene, Cross-Org-Reporting, Konzept-Sharing). *(größeres Feature — vor Umsetzung mit Inhaber abstimmen)*
- ✅ IK-Nummer jetzt im Onboarding (Schritt 1, optional) → fließt in PDFs/Mappe.
- ⬜ Demo-/Trial-PDFs RC4-verschlüsselt → bewusste Conversion-Schranke im kostenlosen Tier (kein Bug); im Trial besteht Vollzugang.
- ✅ AKI-Aufnahmedoku (Beatmungsparameter/Weaning-SBT/Sekretmgmt/Schweigepflicht) + pHKP 3-stufiger Krisenplan vertieft. *(weitere AKI/pHKP-Vorlagen ggf. später)*
- ✅ 1b-`risikoassessment_bogen` rendert ohne klinische Skalen (beobachtungsbasierte Alltagsrisiken).
- ✅ „Early-Win" nach vollständig bearbeitetem QB (Erfolgsmeldung + Sprung zum nächsten QB).
- ✅ „score 1.0 + Ampel rot": Label → „Bearbeitungsstand" + „Anteil beantworteter Fragen – keine Qualitätsnote", neutrale graue Optik.
- ⬜ DOCX-Export im Trial gesperrt → bewusste Conversion-Schranke (kein Bug).
- ⬜ PDF: ENTWURF-Wasserzeichen kann in Tabellen Buchstaben streuen (Render-Artefakt prüfen).
- ⬜ (R1, visuell) PDF-Font-Mix [×2]: Fließtext DejaVu/Helvetica vs. Web-UI Inter → uneinheitlicher Marken-Eindruck; eingebettete Schrift (Source Sans/Noto) wäre hübscher + ReportLab-Mappe-Font angleichen.
- ⬜ (R1, visuell) Mappe-Deckblatt wirkt leer / „Word-97-Optik" → Deckblatt-Redesign (Logo/Wortmarke, klare Typo-Hierarchie).
- ⬜ (R1) Dev-Sprache in Labels [P2]: „Selbsteinschätzungs-Fortschritt", „[ENTWURF]"-Titelpräfix, TrialBanner-„Support"-Wording → laienverständlicher formulieren.

## Offene Hypothesen / zu vertiefen
- (wird von den Runden gefüllt)

## Neue Use-Case-Ideen
- (wird von den Runden gefüllt)
