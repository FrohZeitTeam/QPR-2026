# QPR-2026 — Testbetrieb-Wissensbasis (lebendes Dokument)

> Zentrale Wissensbasis des kontinuierlichen Testuser-Betriebs. Jede Testrunde
> liest dieses Dokument, vermeidet bereits bekannte/behobene Befunde, geht tiefer
> und sucht NEUES. Wird nach jeder Runde konsolidiert (kompakt halten, keine
> Dubletten). Ziel: QPR-2026 bis zum Produktions-Launch kontinuierlich verbessern.

## Steuerung
- **Runde:** 3 abgeschlossen (Squad Readiness-Flow, 5 Tester: Wolf, Lang, Renner, Heil, Osei) → nächste Runde 4
- **Sophistication-Level:** 2  (steigt alle 3 Runden um 1)
- **Kohortengröße:** 5 Tester/Runde · **Kadenz:** stündlich (selbst-erneuernder Cron)
- **Squad-Rotation (nächste Runde = Index 3):** 1 Onboarding&First-Run · 2 Readiness-Flow · 3 Dokumente/Mappe-Qualität · 4 Mobile/Responsive&Barrierefreiheit(WCAG) · 5 Wettbewerbs-Benchmark · 6 Neue Use-Cases/Marktsegmente · 7 Emotion/Trust/Conversion · 8 Performance/Robustheit
- **Nächster Squad-Index:** 3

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

## Runde 2 — neue Befunde (Onboarding & First-Run, konsolidiert, 2026-05-24)

**P1 — vorrangig beheben**
- ⬜ **Report-PDF Heading-Artefakt** [×8, alle Tester] — Überschrift rendert als „Selbsteinschätzungs-Fortschr**54t**%" o.ä.: Prozentwert klebt ohne Trennzeichen an, ersetzt letzte Label-Zeichen. Score-abhängige Variation, aber strukturell reproduzierbar (qlmanage @2000px). **Fix-Commit `0ae1539` (feat/qpr-mvp) vorhanden aber noch nicht deployed.** → Deploy triggern. DRINGEND, 3 Runden unbehoben.
- ⬜ **Kein geführter First-Run nach Registrierung** [×2] — Kalt-Landing auf Dashboard (Lücken-Flut, rote Ampel), kein Welcome-Modal/Wizard/Erstkontakt-CTA. Hohes Absprung-Risiko, v.a. Level-1.
- ⬜ **Report-PDF bei Sparse-Daten (<20 % beantwortet) nahezu blank** [×1] — Stats-Zeile + 80 % Weißraum, kein Gap-Überblick/Empfehlung; wirkt wie Bug. → Mindest-Content oder Report erst ab Schwelle.
- ⬜ **/onboarding-Route Timeout bei authentifiziertem User** [×1] — Client-Guard wartet auf hängenden State-Fetch statt Redirect /dashboard.
- ⬜ **Kein Datenschutz-/Impressum-Link + keine AGB-Checkbox auf Login/Onboarding** [×1] — DSGVO Art. 13; Anbieter (Fröhlich Dienste) beim Erstkontakt unsichtbar.
- ⬜ **Preis (80 €/Mt) + 24-Monate-Mindestlaufzeit nicht im Onboarding** [×1] — erst tief im Konto; Abo-Fallen-Angst bei Skeptiker:innen.
- ⬜ **1b: QB-Labels hartkodiert 1a** [×2] — `lib/qb-labels.ts` QB_LABELS-Map enthält alle 5 1a-Labels; Catalog-API liefert korrekte 1b-Titel, Frontend ignoriert sie. Dashboard zeigt QB2 „Individuell vereinbarte Leistungen"/QB3 „Ärztlich verordnete Maßnahmen"/QB4–QB5 (1b: inexistent). Root cause: `qbLabel()`-Funktion kennt kein pruefteil-Switching. → pruefteil-abhängige Label-Map oder dynamischer Catalog-Fetch.
- ⬜ **1b: Mappe-Slots inhaltlich falsch** [×2] — `/api/mappe/slots` liefert 34 Slots: QB1=6, QB2=3, QB4=4, QB5=21, QB3=**0**. QB3 (QM+Hygiene = 1b-Kernbereich) fehlt komplett; QB4/QB5 existieren in 1b nicht. Slot-Inhaltsfehler: `qb1.risikoassessment` nennt „Sturz/Dekubitus/Ernährung/Schmerz" (1a-klinisch), `qb2.pflegeplanung` nennt „PESR"-Methodik (1a). → pruefteil-Filter in Slot-API + QB3-Slots ergänzen.

**P2**
- ⬜ Mappe/Dokumente: leere Pflichtfelder (Adresse/Telefon als `[bitte im Org-Profil eintragen]`) [×3] — Onboarding Schritt 1 fragt Adresse/Tel nicht ab (IK inzwischen lokal ergänzt, noch nicht live); leer besser ausblenden.
- ⬜ AVV-Banner: kein „Jetzt unterzeichnen"-CTA + keine Laiensprache („Art. 28 DSGVO" ohne Kontext) [×3] — Vertrauens-Killer beim Erstkontakt.
- ⬜ **1b: Template-Bibliothek/Generator nicht pruefteil-gefiltert** [×2] — alle 39 Templates `pruefteil=ALL`; 1b-User kann `fem_dokumentation` (QB4), `pflegeanamnese`, `sturzprotokoll`, `hautbefund_verlaufsbogen` generieren (HTTP 200). → `pruefteil`-Feld befüllen + Generator-Endpoint Org-pruefteil-Check.
- ⬜ Risikoassessment-Bogen: Template-**Beschreibung** nennt noch „Dekubitus/Schmerz" [×1] — PDF-Inhalt ist gefixt, Katalog-Beschreibung nicht.
- ⬜ Assessment-Titel immer `null` → „Assessment: –" im PDF [×2] — kein Benennungsfeld für parallele Checks.
- ⬜ Gap-Liste ohne Erstnutzer-Priorisierung/Nudge [×1] (+ Readiness-CTA ohne Zeit-/Umfangsangabe) — Entscheidungslähmung.
- ⬜ Konto-Tab „Organisation" nicht per Deep-Link (`?tab=organisation`) anspringbar [×1]; Stammdaten-Import unter falschem Tab „Recht & Daten" [×1].

**P3**
- ⬜ QB5 Ampel gelb + Score 0.0 bei 0 % (binär) — erwartet grau/n.a. [×1]; Dashboard-Kachel „0/15 ja" laienunverständlich [×1].
- ⬜ Readiness-Check als „#21"/DB-ID im UI+PDF [×1]; §-Referenz-Inkonsistenz §36 vs. §71 Abs. 1a SGB XI [×1].
- ⬜ Trial-Banner „an den Support wenden" ohne Kontakt-Link [×2]; `POST /assessments` idempotent ohne Feedback (200 statt 409) [×1].

## Runde 3 — neue Befunde (Readiness-Flow, konsolidiert, 5 Tester, 2026-05-24)

**P1 — vorrangig beheben (fachlich/methodisch)**
- ⬜ **QB4-Freitextitems fälschlich als „Lücken"** [Wolf] — `GET …/gaps` listet QB4-freitext (QB4.1.1/1.2/2.3) mit `status=offen` als Defizit; QB4 ist kein Bewertungsbereich. → freitext-Items aus Gaps ausschließen.
- ⬜ **freitext-Status-Schema fehlerhaft/undokumentiert** [Wolf+Heil] — `PUT …/answers` mit freitext-Status → 422; es gibt keinen semantischen Wert für reine Beobachtung (QB2 Gewalt/Vernachlässigung). Workaround `erfuellt` → Report zeigt „5× erfüllt" statt Notizen — fachlich absurd. → freitext nur `note` ohne Pflicht-status ODER Enum `beobachtet/erfasst`; erlaubte Werte je Typ dokumentieren.
- ⬜ **Gesamtampel „rot" trotz QB1–QB3 grün + Score mischt Skalen** [Osei] — QB5-Rot dominiert; `overall_score` mischt ABCD+binär+freitext; D-Befunde (echtes MD-K.O.) ohne Extragewicht → verfälschtes Risikobild. → getrennte Ampeln Ergebnisqualität (QB1–3) vs. QM/Hygiene (QB5) + D-Sofortalarm.
- ⬜ **Kein Stichproben-/Ergebnisqualität-Kontext im Frontend** [Osei] — Tool misst Dokumenten-Readiness; Hinweis „MD prüft Personen-Stichprobe vor Ort" nur im PDF-Disclaimer, nicht im Dashboard/Wizard → Gefahr falscher Sicherheit (gute Doku, schwache Praxis → 91 %/grün).
- ⬜ **Deploy-Stau:** Report-Heading-Fix `0ae1539` + IK-Onboarding + „Bearbeitungsstand"-Labels + 1b-Risiko + Early-Win + AKI/pHKP liegen committet auf `feat/qpr-mvp`, **Server läuft noch altem Code** → mehrere ⬜/✅-Befunde sind reine Deploy-Issues. **Deploy auslösen.**

**P2**
- ⬜ **QB-Navigation ohne URL-Sync** [Renner+Osei, visuell] — `/readiness/[id]/qb/[key]` → 404, `?qb=QB5` ignoriert (kein `useSearchParams`), Browser-Back bricht Wizard-Kontext. → `useSearchParams` + `router.replace` beim QB-Wechsel.
- ⬜ **`POST /assessments` still idempotent + kein Rename** [Lang+Renner] — bestehendes aktives Assessment → 200 mit altem (null-)Titel, neuer Titel ignoriert, kein PATCH-Rename (405). Berater-Workflow „Check benennen" bricht lautlos.
- ⬜ **Kein CSV/XLSX-Gap-Export** [Lang] — `/gaps.csv` → 404; Gap-Liste unpriorisiert (kein D>C>B-Sort). Beraterinnen brauchen Excel-Arbeitsgrundlage.
- ⬜ **QB2 auftragsabhängige ~25 Items als Schein-Lücken** [Wolf] — kein Filter-UI/Batch-`entfaellt`, `filter_hinweis=None`. → Leistungsbereich-Auswahl beim QB2-Einstieg.
- ⬜ **Report-PDF Seite 1 weitgehend leer (56–91 % Abdeckung)** [Wolf+Osei] — nach Stats-Zeile 70–80 % Weißraum; QB-Ampeltabelle/Top-Lücken erst S.2. → QB-Ampeltabelle + Top-5 (D zuerst) auf S.1.
- ⬜ **QB3.1.1 Helptext irreführend** [Wolf] — nennt „31 HKP-Maßnahmen (3.1.1–3.1.31)", Katalog hat 4 Items. → „gemeinsamer Prüfkern für alle 31 HKP-RL-Maßnahmen".

**P3**
- ⬜ ENTWURF-Wasserzeichen fragmentiert in 1b-Tabellen (`betreuungsplanung_1b`, „EN|TW|URF") [Heil] — schärft bekannten ⬜.
- ⬜ Deep-Link `/readiness/{token}` 404 (nur `{db_id}` routbar) [Wolf]; `negative_folgen` ohne C/D-Erklärung (Tooltip „C=Lücke o. Gefährdung | D=eingetretene Gefährdung") [Wolf].
- ⬜ Konto-Tab `#organisation`/`?tab=` Deep-Link kaputt (Handler kennt nur `#vereinbarungen`/`#abo`) [Renner]; Trial-Banner kein `mailto:` (SUPPORT_EMAIL in `UpgradeHint.tsx` vorhanden) [Renner].
- ⬜ Assessment-Titel `null` → „Assessment: –" im PDF [×4 kumuliert].

## Offene Hypothesen / zu vertiefen
- First-Run ohne Guided Onboarding → Abbruchrate? A/B-Test Welcome-Modal vs. kein Modal.
- Sparse-Report (<20 %): Mindest-Content (Gap-Top-10) ODER Report-Lock bis Schwelle — welches besser?
- QB2-Leistungsbereich-Filter: Wizard-Selektion vs. automatische Konto-Toggle-Übernahme — was ist skalierbarer?
- D-Befund als K.O.-Kriterium: Sofort-Alarm bei D-Antwort (Dashboard-Banner, Hervorhebung Gap-Liste)?
- QB-Trennung Ergebnisqualität (QB1–QB3) vs. QM/Hygiene (QB5) — separate Ampeln sinnvoll?
- QB-URL-Sync: `?qb=QB3` im Browser → direkter Einstieg in QB — nötig für Power-User/Bookmarks/Shared-Links.

## Neue Use-Case-Ideen
- Mischbetrieb 1a + 1b in einer Einrichtung — getrennte Mappe-Struktur je Prüfteil nötig.
