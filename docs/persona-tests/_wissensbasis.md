# QPR-2026 — Testbetrieb-Wissensbasis (lebendes Dokument)

> Zentrale Wissensbasis des kontinuierlichen Testuser-Betriebs. Jede Testrunde
> liest dieses Dokument, vermeidet bereits bekannte/behobene Befunde, geht tiefer
> und sucht NEUES. Wird nach jeder Runde konsolidiert (kompakt halten, keine
> Dubletten). Ziel: QPR-2026 bis zum Produktions-Launch kontinuierlich verbessern.

## Steuerung
- **Runde:** 8 abgeschlossen (Squad Emotion/Trust/Conversion, 5 Tester) → nächste Runde 9
- **Sophistication-Level:** 4  (Level 4 ab Runde 7)
- **Kohortengröße:** 5 Tester/Runde · **Kadenz:** stündlich (selbst-erneuernder Cron)
- **Squad-Rotation:** 1 Onboarding&First-Run · 2 Readiness-Flow · 3 Dokumente/Mappe-Qualität · 4 Mobile/Responsive&Barrierefreiheit(WCAG) · 5 Wettbewerbs-Benchmark · 6 Neue Use-Cases/Marktsegmente · **7 Emotion/Trust/Conversion** · 8 Performance/Robustheit
- **Nächster Squad-Index:** 8 (Runde 9)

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
- ⬜ **Kein Multi-Standort/Gruppen-Tier** [strukturell, R7-4 Hansen visuell+API bestätigt] — kein `parent_org_id` im DB-Schema, kein Org-Switch-Endpoint, kein Cross-Org-Assessment-Zugriff (`?all=true` und `?org_id=N` liefern nur eigene Org), kein Verbund-Dashboard. `traeger_name` ist nur Textfeld ohne DB-Relation. Träger-Use-Case = 0 % abgedeckt. Anforderungs-Konzept in R7-4-Bericht. *(DB-Migration + neues Tier nötig, vor Träger-Akquise abstimmen)*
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
- ⬜ **Report-PDF Heading-Artefakt** [×8, alle Tester] — Überschrift rendert als „Selbsteinschätzungs-Fortschr**54t**%" o.ä.: Prozentwert klebt ohne Trennzeichen an. **R6-4 (Fischer): bei 100%-Bearbeitungsstand nicht reproduzierbar** — unklar ob deployed oder nur bei <100% triggerbar. Bei nächstem Sparse-Assessment erneut prüfen.
- ⬜ **Kein geführter First-Run nach Registrierung** [×2] — Kalt-Landing auf Dashboard (Lücken-Flut, rote Ampel), kein Welcome-Modal/Wizard/Erstkontakt-CTA. Hohes Absprung-Risiko, v.a. Level-1.
- ⬜ **Report-PDF bei Sparse-Daten (<20 % beantwortet) nahezu blank** [×1] — Stats-Zeile + 80 % Weißraum, kein Gap-Überblick/Empfehlung; wirkt wie Bug. → Mindest-Content oder Report erst ab Schwelle.
- ⬜ **/onboarding-Route Timeout bei authentifiziertem User** [×1] — Client-Guard wartet auf hängenden State-Fetch statt Redirect /dashboard.
- ⬜ **Kein Datenschutz-/Impressum-Link + keine AGB-Checkbox auf Login/Onboarding** [×1] — DSGVO Art. 13; Anbieter (Fröhlich Dienste) beim Erstkontakt unsichtbar.
- ⬜ **Preis (80 €/Mt) + 24-Monate-Mindestlaufzeit nicht im Onboarding** [×1] — erst tief im Konto; Abo-Fallen-Angst bei Skeptiker:innen.
- ✅ **1b: QB-Labels hartkodiert 1a** [×2] — behoben. R6-4 (Fischer) bestätigt: Dashboard + Wizard zeigen QB1 „Sichere & vereinbarte Betreuung", QB2 „Weitere Qualitätsaspekte", QB3 „Gut organisiert (QM & Hygiene)" — kein QB4/QB5. `qb-labels.ts` enthält pruefteil-bewusstes `QB_INFO`-Objekt + `qbInfo(key, pruefteil)`-Funktion.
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

## Runde 5 — neue Befunde (Mobile/Barrierefreiheit, Nowak R5-1, 2026-05-24)

**P1 — neu**
- ⬜ **QB-Selektor Wizard: QB3–QB5 mobile nicht sichtbar / kein Scroll-Indikator** [Nowak, visuell] — Bei 390px CSS-Breite zeigt die QB-Auswahlleiste exakt 1,5 Karten (QB1 voll, QB2 angeschnitten). QB3 (HKP), QB4, QB5 (QM/Hygiene) sind vollständig verdeckt, kein Fade/Pfeil/Chip als Scroll-Hinweis. WCAG 1.3.1/2.4.3-kritisch. Beleg: `qb_selector_full.png`. → `overflow-x:auto` + rechts Fade-Gradient ODER Accordion-Umbau (mobile-first).

**P1 — Schärfung**
- ⬜ **QB-Deep-Link `/readiness/{token}/qb/{QB_KEY}` = 404** [Nowak, visuell, ×4 kumuliert] — Bestätigt via Screenshot: Next.js-404. Bereits R3 (P2), R4, jetzt R5 → Hochstufung auf P1. Browser-Back wirft User aus dem Wizard. Beleg: `_readiness_…_qb_QB1_m.png`.

**P2 — Schärfungen**
- ⬜ **Report-PDF bei 39 % Bearbeitungsstand: ~70 % Weißraum** [Nowak, visuell, ×3 kumuliert] — Seite 1: nur Stats-Zeile + Hinweis-Box, dann Leerraum. Keine QB-Ampeltabelle, keine Top-Lücken. Beleg: `report_preview.png`. Schärft R2/R3-Befund.
- ⬜ **QB4-Freitext erscheint weiterhin als Lücke** [Nowak, API, ×2] — `GET /gaps` → `QB QB4: 6 gaps` (alle `offen`). QB4 ist kein Bewertungsbereich. Schärft R3-Befund mit neuem API-Beleg.

**P2 — neu**
- ⬜ **Nav-Header 5 Elemente auf 390px — Org-Name 2-zeilig, Viewport-Verlust** [Nowak, visuell] — Hamburger + „Pflege Nowak" (2 Zeilen) + Prüfteil-Badge + Testphase-Badge + „Inhaber/in" + Logout. WCAG 1.4.10 (Reflow). Beleg: `dash_header.png`. → Testphase-Badge + Rolle ins Hamburger-Menü.

**P3 — Schärfungen**
- ⬜ **Assessment-Titel `null` → „#42"** [Nowak, ×5 kumuliert] — seit R2, kein Benennungsfeld im UI.
- ⬜ **Konto `?tab=organisation` Deep-Link** [Nowak, ×4 kumuliert] — weiterhin ignoriert.
- ⬜ **AVV-Banner auf /konto: 5-Zeilen-Fließtext, CTA als Inline-Link** [Nowak, visuell] — Button-CTA wäre deutlicher. Beleg: `_konto_m.png`.

**Fragen-/Antwort-Design (Querschnitt)**
- ⬜ **ABCD-Selbsteinschätzung D/C-feindlich — systematische Verzerrung** [Nowak] — D-Antworten sind selbstbelastend, werden vermieden. Ja/Teilweise/Nein-Übersetzung von ABCD ist sinnvoll, aber Fragen müssen dokumentenbasiert/objektiv umformuliert werden. Konkrete Reformulierungen: QB2.5.1 (Körperpflege-Nachweisbarkeit statt Ja/Nein-Durchführung) und QB5.3.4 (Stellenbeschreibung vorhanden statt subjektive Zeitfrage). Fehlender Pfad C/D → konkreter Maßnahmen-Vorschlag + Dokument-Generator.

---

## Runde 5 — neue Befunde (Mobile/Barrierefreiheit, Aydin R5-4, 2026-05-24)

**P1 — neu**
- ⬜ **Skip-Link fehlt — gesamte Sidebar/Topbar bei jedem Seitenaufruf durchtabben** [Aydin] — `layout.tsx` hat kein `<a href="#main-content">` und `<main>` hat keine `id`. Für motorisch eingeschränkte Tastatur-Nutzer bei jedem Seitenaufruf 9+ Tab-Stops zu überwinden (7 Nav + Topbar). WCAG 2.4.1 Bypass Blocks (A). Fix: 1-Zeilen-Change in `layout.tsx`.
- ⬜ **Mobiles Sidebar-Drawer: Tab-Trap unvollständig** [Aydin] — `AppSidebar.tsx` fokussiert erstes Element beim Öffnen (gut), fängt aber `Tab`-Key nicht ab — Fokus entweicht in verdeckten Seiteninhalt (kein `inert`). Gleiches Problem: `ReleaseDocModal`, `VersionsModal`, `RejectDocModal`, `EditDocModal` — alle haben nur Escape-Handler, kein Tab-Wrapping. `DocPreviewModal` ist Positivbeispiel. WCAG 2.1.2 No Keyboard Trap (inverted).

**P2 — neu**
- ⬜ **StatusSelector `role="group"` anonym — Screenreader ohne Fragetext-Kontext** [Aydin] — `aria-label="Status auswählen"` ist generisch; kein `aria-labelledby` auf den Fragetext in `ItemRow`. Bei 10 QB1-Items hintereinander hört SR-User stets „Gruppe: Status auswählen – Ja, Teilweise, Nein" ohne zu wissen, auf welche Frage sich das bezieht. Fix: `id` auf `<p>`-Fragetext + `aria-labelledby` auf Gruppe.
- ⬜ **Help-Icon-Button in `ItemRow` ohne `aria-label`** [Aydin] — Icon-only-`<button>` hat nur `title="Hinweis anzeigen"` (von TalkBack/VoiceOver Touch nicht vorgelesen). `grep aria-label ItemRow.tsx → 0`. Fix: `aria-label={`Hinweis zu ${item.item_code} anzeigen`}` + `aria-controls={`help-${item.item_code}`}`.
- ⬜ **QB-Tabs ohne `aria-current` — aktiver QB für Screenreader unsichtbar** [Aydin] — `QbTabs.tsx` implementiert kein `role="tablist"` (pragmatisch OK) aber auch kein `aria-current="true"` auf dem aktiven Button. Aktiver Zustand nur visuell (Farbe/Rahmen). Fix: `aria-current={isActive ? "true" : undefined}` (1 Zeile).

**Fragen-/Antwort-Design (Querschnitt, 1b)**
- ⬜ **QB3.3.4 `binaer`: „genügend Zeit" — subjektiv und selbstbelastend** [Aydin] — „genügend" normativ undefiniert; ehrliches „Nein" dokumentiert eigene Unterversorgung → systematische Verzerrung Richtung „Ja". Vorschlag: auf nachweisbare Stundenregelung / Stellenbeschreibung umformulieren.
- ⬜ **QB3.1.1 `binaer`: „geeignete QM-Maßnahmen" — zu unspezifisch** [Aydin] — Ohne Mindeststandard-Definition entscheidet jeder selbst. Vorschlag: Checkliste konkreter Instrumente (Fallbesprechungsprotokoll, internes Audit-Dokument).

---

## Runde 4 — neue Befunde (Dokumente/Mappe-Qualität, Krüger R4-3, 2026-05-24)

**P1 — neu**
- ⬜ **Stiller Overwrite beim Wiederholen der Generierung** [Krüger, ×3] — `POST /api/generator/generate` mit demselben `template_id` ersetzt das Vorgänger-Dokument ohne Warnung, Confirm-Dialog oder Versioning-Increment. Alte ID→404, Version bleibt `v=1`. Die `versioning`-Capability ist im Trial aktiviert, aber `document_group_id` wird pro Generation neu vergeben statt inkrementell. Betrifft alle Templates. → Confirm-Dialog „Entwurf ersetzen?" + alte Version als v2 in derselben Gruppe aufbewahren. **Datenverlust-Risiko.**

**P2 — neu**
- ⬜ **PDF-Header-Titel bricht bei langen Dokumentnamen um** [Krüger, visuell, ×2] — Rechte Kopfzeilen-Spalte: „Pflege-/ Betreuungsanamnese" (3 Zeilen) und „Risikoassessment-" / „Bogen" (2 Zeilen) + ID-Wiederholung umbricht ebenfalls. Kurze Titel (Hygieneplan, QM-Handbuch) OK. Fix: `font-size` reduzieren bei Titeln >20 Zeichen oder `white-space: nowrap` + ellipsis in Kopfbox. Belege: `doc102_header_zoom.png`, `doc105_header_zoom.png`.
- ⬜ **Mappe-TOC `(gültig: – – –)` für alle Entwürfe** [Krüger, visuell] — Drei separate Null-Felder (valid_from / valid_until / review_date) erzeugen kryptisches Dash-Tripel. Vogt (R4-2) meldete ähnlich als Dev-Sprache im ToC. Schärfung: Bei status=entwurf entweder `(Entwurf — noch nicht freigegeben)` oder Datum-Block ganz ausblenden. Beleg: `mappe_toc_zoom.png`.

**P3 — Schärfungen**
- ⬜ **Konto `?tab=organisation` Deep-Link weiterhin kaputt** [Krüger, visuell, ×3 kumuliert] — Screenshot bestätigt: Query-Param wird ignoriert, landet immer auf Tab „Profil & Sicherheit". Bereits R2+R3 gemeldet. Beleg: `_konto_tab_organisation.png`.
- ⬜ **API-Runbook-Key-Mismatch: `extra_fields` vs. `context`** [Krüger] — `GenerateRequest`-Schema erwartet `context: dict`, externe Doku/Runbook nennt `extra_fields`. Frontend ist korrekt. Kein End-User-Bug, aber Integratoren-Falle + Tech-Support-Risiko.

---

## Runde 4 — neue Befunde (Dokumente/Mappe-Qualität, konsolidiert, 5 Tester, 2026-05-24)

**P1 — vorrangig beheben**
- ⬜ **Mappe nicht navigierbar** [Bergmann, visuell] — 35-seitige Gesamtmappe: TOC ohne Seitenzahlen, keine PDF-Bookmarks (`get_toc()=[]`), jedes Dok zählt „Seite 1 von N" neu statt global. MD-Gutachter kann nicht navigieren. → ReportLab-Bookmarks + globale Seitenzahl + TOC-Seitenzahl beim Merge.
- ⬜ **Stiller Overwrite = Datenverlust** [Krüger] — erneutes `POST /generator/generate` auf dasselbe Template löscht das Vorgänger-Dokument ohne Warnung/Versionierung (alte ID → 404); `versioning`-Capability im Trial aktiv aber ungenutzt. Reproduzierbar über alle Templates.
- ⬜ **1b Mappe-Deckblatt falsche Rechtsgrundlage** [Fischer, visuell] — Deckblatt trägt „§ 71 Abs. 1a SGB XI" statt „§ 36 SGB XI"; jede 1b-Mappe falsch beschriftet, beim MD sofort auffällig. → Deckblatt pruefteil-abhängig.
- ⬜ **1b: 1a-Klinik-Dokumente nicht blockiert** [Fischer, visuell] — `fem_dokumentation` (QB4, in 1b inexistent) erzeugbar, landet in Mappe unter QB2; Hautbefund mit DNQP-Dekubitusprophylaxe verstärkt 1a-Kontamination. → Generator-pruefteil-Filter (vgl. R2/R3-Befund, jetzt mit Mappe-Beleg).
- ⬜ **AKI/pHKP-Dokumente ohne dedizierten Mappe-Slot** [Brandt R4, Kessler R7-2, ×2] — alle 6 AKI/pHKP-Templates (`slot_key=null`) fallen in Catch-All `qb3.aerztl_verordnungen`; Mappe-Checkliste listet keine AKI-Pflichtbelege (§132l-Vertrag, Beatmungsprotokoll, Gerätewartung/MPBetreibV, Weaningpotenzial-Nachweis) → Vollständigkeitsprüfung für AKI-Dienst faktisch unmöglich. → Dedizierte Slots: `qb3.aki_aufnahme`, `qb3.aki_risikoplan`, `qb3.aki_beatmungsprotokoll` (Upload), `qb3.phkp_aufnahme`, `qb3.phkp_krisenplan`.
- ⬜ **Deploy-Stau (bestätigt durch 2 Tester)** [Bergmann+Brandt] — Live: IK/Adresse leer (`[bitte im Org-Profil eintragen]`) auf Deckblatt/Headern; AKI-Aufnahmedoku live noch dünn (kein SBT/Sekretmgmt/Schweigepflicht). Fixes liegen committet auf `feat/qpr-mvp`. → **Deploy.**

**P2**
- ⬜ **Brand-Farb-Split** [Vogt, visuell] — Deckblatt (ReportLab) Navy #1a3a5c vs. Dokumente (WeasyPrint) Teal #1a6b7a/#2e8b9a → zwei Primärfarben in einem Bundle. + **Font-Bruch** Helvetica (Deckblatt) vs. DejaVu (Inhalt). → gemeinsames Design-Token + Font-Set (schärft R1-Font-Mix-Befund mit Beleg).
- ⬜ **PDF-Header-Titel bricht bei langen Namen mehrzeilig** [Krüger, visuell] — Titel >~20 Zeichen (Pflegeanamnese, Risikoassessment-Bogen) erzeugen fragmentierte 2–3-Zeilen-Kopfzeile im rechten Header-Kasten; sieht wie Layout-Bug aus.
- ⬜ **Kein Dokument-Detail/Vorschau-Route** [Vogt] — `/dokumente/{id}` → 404; kein Inline-PDF-Preview, nur Direkt-Download (für Laien unzugänglich).
- ⬜ **34/42 Mappe-Slots leer ohne Erzeugen-Pfad + Rate-Limit 429 bei Burst** [Bergmann] — leere Slots ohne Template-Link; 429 nach 2–3 schnellen Generate-Calls bremst QMB-Workflow (8–15 Docs). → „Entwurf erzeugen"-Button je Slot + Rate-Limit für auth. User anheben.
- ⬜ **Wasserzeichen überlagert Formular-/Tabellenfelder** [Vogt, visuell] — BBox y=244–617 mittig auf jeder Seite (PESR-Tabelle, CIRS-Felder). → diagonaler Rand + opacity 15 % (schärft bekannten ⬜).
- ⬜ **TOC-Typ-Label ignoriert `type_label`** [Bergmann, Code] — `pruefungsmappe_service.py` labelt Gewaltschutzkonzept als „Formular/Nachweis".

**P3**
- ⬜ Dev-Sprache im Mappe-TOC (`[Konzept] [ENTWURF] … (gültig: – – –)`) [Vogt]; Monospace-Optik für Doku-ID/Labels [Vogt].
- ⬜ Mappe/Dokumente-Tab ohne URL-Sync (`/dokumente/mappe` → 404, nicht bookmarkbar) [Bergmann]; Änderungshistorie-Seite ~75 % Leerraum + Wasserzeichen [Bergmann].

---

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
- ✅ **Gap-CSV-Export** [R7-4 Hansen] — `GET /api/readiness/assessments/{token}/gaps.csv` → HTTP 200, korrektes CSV (QB; Aspekt-Code; Aspekt; Prüfpunkt; Frage; Status; Negative Folgen; Nachweis/Beleg; Notiz). War in R3/R5/R6 als 404 gemeldet, jetzt deployed. Schärfung: für Träger-Workflow fehlt Standort-Spalte (für Multi-Org-Phase).
- ⬜ **QB2 auftragsabhängige ~25 Items als Schein-Lücken** [Wolf] — kein Filter-UI/Batch-`entfaellt`, `filter_hinweis=None`. → Leistungsbereich-Auswahl beim QB2-Einstieg.
- ⬜ **Report-PDF Seite 1 weitgehend leer (56–91 % Abdeckung)** [Wolf+Osei] — nach Stats-Zeile 70–80 % Weißraum; QB-Ampeltabelle/Top-Lücken erst S.2. → QB-Ampeltabelle + Top-5 (D zuerst) auf S.1.
- ⬜ **QB3.1.1 Helptext irreführend** [Wolf] — nennt „31 HKP-Maßnahmen (3.1.1–3.1.31)", Katalog hat 4 Items. → „gemeinsamer Prüfkern für alle 31 HKP-RL-Maßnahmen".

**P3**
- ⬜ ENTWURF-Wasserzeichen fragmentiert in 1b-Tabellen (`betreuungsplanung_1b`, „EN|TW|URF") [Heil] — schärft bekannten ⬜.
- ⬜ Deep-Link `/readiness/{token}` 404 (nur `{db_id}` routbar) [Wolf]; `negative_folgen` ohne C/D-Erklärung (Tooltip „C=Lücke o. Gefährdung | D=eingetretene Gefährdung") [Wolf].
- ⬜ Konto-Tab `#organisation`/`?tab=` Deep-Link kaputt (Handler kennt nur `#vereinbarungen`/`#abo`) [Renner]; Trial-Banner kein `mailto:` (SUPPORT_EMAIL in `UpgradeHint.tsx` vorhanden) [Renner].
- ⬜ Assessment-Titel `null` → „Assessment: –" im PDF [×4 kumuliert].

## Runde 5 — neue Befunde (Mobile/Barrierefreiheit, Brandt R5-2, 2026-05-24)

**P1 — vorrangig beheben**
- ⬜ **QB-Sub-Route `/readiness/{token}/qb/{qb_key}` → 404** [Brandt, visuell, ×1] — Next.js liefert „404 This page could not be found" für alle QB-spezifischen Deep-Links im Wizard. Browser-Back auf Mobile bricht Readiness-Workflow komplett. Schärft R3-Befund „QB-Navigation ohne URL-Sync": Route selbst fehlt, nicht nur der Sync. → Route `app/(app)/readiness/[id]/qb/[qb_key]/page.tsx` erstellen ODER QB-Wechsel ausschließlich clientseitig ohne separate Route.

**P2 — neu (mobil)**
- ⬜ **Status-Buttons zu klein für Fingerbedienung** [Brandt, visuell, ×1] — `px-3 py-1 text-xs` in `StatusSelector.tsx` ergibt ca. 28–32 px Touch-Target (WCAG 2.5.5: min. 44 px). Vier Buttons „Ja/Teilweise/Nein/entfällt" in einer Zeile auf 390 px; Vertipper zwischen benachbarten Buttons wahrscheinlich. Folgeabfrage-Buttons ebenfalls untermaßig. → `min-h-[44px] py-2 px-4` für Mobilbreiten; ggf. Buttons untereinander stapeln.
- ⬜ **Navbar auf Mobile zu gedrängt** [Brandt, visuell, ×1] — Auf 390 px: Hamburger + Org-Name (zweizeilig) + Prüfteil-Badge + Testphase-Badge + Rollen-Label + Logout = 6 Elemente; Navbar ~56 px hoch. → Org-Name kürzen (max 15 Zeichen + Ellipse); Prüfteil/Rollen-Info in Hamburger-Menü.
- ⬜ **Lückenliste /dashboard ohne QB-Badge** [Brandt, visuell, ×1] — Lücken-Karten zeigen keine QB-Zugehörigkeit; CTA „Alle Lücken anzeigen" kaum sichtbar (grauer Klein-Link). → QB-Badge farbig je Karte; CTA als vollbreiter Sekundär-Button.

**Fragen-/Antwort-Design (neu)**
- ⬜ **Generische ABCD-Buttons für alle 63 ABCD-Fragen** [Brandt, ×1] — „Ja/Teilweise/Nein/entfällt" ist zu undifferenziert; fragenspezifische Antwortstufen würden Bias reduzieren und Informationsgewinn erhöhen. Priorität: QB1.2.1 (Risiken) und QB5.1.2 (Expertenstandards) als Piloten. Kein Bug, aber methodische Qualitätsschwäche.
- ⬜ **Helptext-Tooltips auf Mobile nicht erreichbar** [Brandt, ×1] — Glossar-Tooltips (hover-basiert) funktionieren auf Touch-Geräten nicht zuverlässig (tap öffnet/schließt sofort). → Tap → Modal oder persistentes Inline-Panel.

---

## Runde 5 — neue Befunde (Mobile/Barrierefreiheit, Pohl R5-5, 2026-05-24)

**P1 — neu**
- ⬜ **StatusSelector-Buttons ~28 px — WCAG 2.5.5 Touch-Target-Verletzung** [Pohl, ×2 kumuliert mit Brandt] — `StatusSelector.tsx` `px-3 py-1` = ca. 28–32 px Höhe. Alle Antwort-Buttons (A/B/C/D, Ja/Nein, Teilweise, entfällt) betroffen. Direkte Fehleingaben auf iPad. → `min-h-[44px] py-2 px-4`; bei ABCD ggf. `flex-col sm:flex-row`.
- ⬜ **InfoTooltip hover-only + 18 px Button — Touch stumm + WCAG 2.5.5** [Pohl, ×1] — `InfoTooltip.tsx`: 18×18 px Trigger-Button (unter 44 px), Tooltip nur `group-hover:opacity-100`. Auf iPad: Tooltip nicht erreichbar. Im Topbar-Header kollidiiert `bottom-full`-Bubble mit Browser-Chrome. 7+ Stellen im App betroffen (QB-Labels, Katalogfragen, Bearbeitungsstand). → Trigger auf 44 px; Bubble-Flip-Logic; Mobile-Fallback als `<dialog>`-Overlay.

**P2 — neu**
- ⬜ **Topbar Org-Name ohne Overflow-Schutz** [Pohl, visuell, ×2 kumuliert mit Brandt] — `AppTopbar.tsx`: `<span>{org.name}</span>` ohne `truncate`/`max-w`. Bei langen Org-Namen (>~20 Zeichen) springt der Header. Bestätigt: Mobile-Screenshot zeigt knappen Sitz ohne Reserve. → `truncate max-w-[120px] sm:max-w-[200px]`; Prüfteil-Badge auf <640px ohne `?`-Icon.
- ⬜ **Konto-Tabs wrappen auf 2 Zeilen — Border-b fehlt unter Zeile 2** [Pohl, visuell, ×1] — `konto/page.tsx` `flex flex-wrap gap-1 border-b` → auf ~390–600 px werden 5 Tabs zweizeilig. Border-b-Linie nur unter erster Reihe → wirkt kaputt. → `overflow-x-auto whitespace-nowrap` oder Grid mit Kurz-Labels.

**P3 — neu**
- ⬜ **Breakpoint-Lücke 640–1023 px: kein md: (768 px iPad-Portrait)** [Pohl, ×1] — Keine `md:`-Klassen in `dashboard/page.tsx`, `readiness/[id]/page.tsx` oder `layout.tsx`. Readiness-Header `flex-col lg:flex-row` bleibt bis 1023 px gestapelt; Schnellzugriff `sm:grid-cols-3` springt bei 640 px direkt auf 3 Spalten. iPad-Portrait-Viewport hat kein spezifisches Optimum. → `md:flex-row` für Readiness-Header; `md:grid-cols-2 lg:grid-cols-3` für QB-Karten.

**Fragen-/Antwort-Design (Querschnitt)**
- ⬜ **QB5.1.1 `binaer`: „geeignet" normativ undefiniert → Sozialerwünschtheitsverzerrung** [Pohl] — „Werden geeignete Maßnahmen zur Identifizierung von Qualitätsdefiziten durchgeführt?" — „geeignet" nicht messbar. Vorschlag: „Führen Sie mindestens eine regelmäßige QM-Maßnahme durch — z. B. Fallbesprechung, interne Begehung oder Audit — und ist das dokumentiert?"
- ⬜ **QB5.2.2 `binaer`: Konformitätsfrage ohne Nachweisoperationalisierung** [Pohl] — „Sind die Inhalte konform mit den KRINKO-Empfehlungen (RKI)?" — kein Datum/Prüfnachweis-Anker. Vorschlag: „Wurde Ihr Hygieneplan in den letzten 2 Jahren anhand aktueller KRINKO-/RKI-Empfehlungen überprüft und aktualisiert (Datum dokumentierbar)?"

---

## Runde 5 — neue Befunde (Mobile/Barrierefreiheit WCAG, Vogt R5-3, 2026-05-24)

**P1 — WCAG-Blocker (neu)**
- ⬜ **CTA-Farbe #2e86c1 auf Weiß: Kontrast 3.97 : 1 — WCAG AA FAIL** [Vogt, visuell, WCAG 1.4.3, ×1] — Alle primären Buttons mit `bg-cta` + weißem Text. Kleines Button-Label = Normalschrift → benötigt 4.5 : 1. → CTA auf #1a5276 (petrol-600, ~6 : 1) anheben.
- ⬜ **Ampel-Gelb (#c6892a, 2.99 : 1) und Ampel-Grün (#2e8b57, 4.25 : 1) auf Weiß WCAG AA FAIL** [Vogt, visuell, WCAG 1.4.1+1.4.3, ×1] — Ampelfarben = zentrales Bedeutungssystem, 2 von 3 bestehen AA nicht. Farbe allein als Bedeutungsträger (WCAG 1.4.1). → Gelb → #a86b1a (4.6:1), Grün → #1e7040 (4.7:1) + Textzusatz.
- ⬜ **Item-Code-Labels (font-mono text-gray-400) auf Weiß: 2.54 : 1 — WCAG AA FAIL** [Vogt, visuell, WCAG 1.4.3, ×1] — `ItemRow.tsx` Z.166, gray-400 = #9ca3af. → `text-gray-500` (#6b7280, 4.83:1).
- ⬜ **Mobile-Navigation fehlt komplett** [Vogt, visuell, WCAG 2.1.1, ×1] — Sidebar auf 390px ohne Hamburger → App vollständig unnavigierbar (schärft Nowak + Brandt R5). Beleg: `_dashboard_m.png`.

**P2 — neu**
- ⬜ **gray-400 (#9ca3af) als informativer Text (Labels, Zeitstempel)** [Vogt, ×1] — 2.54:1 auf Weiß. → alle informativen Labels auf `text-gray-500` (4.83:1).
- ⬜ **Fokus-Ring = CTA-blau #2e86c1 (3.97:1 auf Weiß) — WCAG 2.4.7** [Vogt, ×1] — `globals.css` Z.43. → Ring auf petrol-700 #144060 + `ring-offset-2`.
- ⬜ **Konto `?tab=organisation` Deep-Link kaputt** [Vogt, ×4 kumuliert → P2 hochgestuft] — Bestätigt R2+R3+R4+R5. Bookmark-Navigation bricht (Barrierefreiheitsimpact).

**P2 — Fragen-/Antwort-Design (neu)**
- ⬜ **QB1.1 (Item 161): Doppelfrage + subjektive Formulierung** [Vogt] — Zwei Teilfragen, kein Beleghinweis, soziale Erwünschtheitsverzerrung. → QB1.1a „Nutzen Sie Standardformular?" + QB1.1b „Werden Ressourcen (nicht nur Defizite) erfasst?"
- ⬜ **QB4.2 (Item 228): Suggestivfrage „Wie wurde reagiert?" ohne „keine Anzeichen"-Option** [Vogt] — Setzt Reaktion voraus. → QB4.2a Ja/Nein/Unklar ob Anzeichen + QB4.2b Freitext nur bei Ja/Unklar.

---

## Runde 6 — neue Befunde (Wettbewerbs-Benchmark, Fischer R6-4, 2026-05-24)

**Vorbemerkung:** QB-Labels 1b im Frontend korrekt (QB1/QB2/QB3) — R2-P1-Bug **bestätigt behoben**. Heading-Artefakt nicht reproduzierbar bei 100%-Bearbeitungsstand.

**P1 — vorrangig beheben (1b-Kernfehler)**
- ⬜ **Mappe-Deckblatt §71 statt §36 für 1b [visuell bestätigt, ×3 kumuliert R4+R6]** [Fischer, visuell] — Deckblatt trägt „§ 71 Abs. 1a SGB XI" statt „§ 36 SGB XI". Für jeden MD-Gutachter und QMB sofort auffällig; untergräbt den gesamten 1b-USP. Bekannter R4-Befund — erste Screenshot-Bestätigung. → `pruefungsmappe_service.py` Deckblatt pruefteil-abhängig rendern.
- ⬜ **Template-Pruefteil-Filter fehlt: 1a-Templates für 1b-Org erzeugbar [API-Beleg, ×2 Schärfung R2+R6]** [Fischer, API] — `POST /api/generator/generate` mit `fem_dokumentation`, `pflegeanamnese`, `sturzprotokoll` für pruefteil=1b-Org → HTTP 200. Alle 39 Templates `pruefteil=ALL`. 1a-klinische Dokumente landen in 1b-Mappe → MD-Kontamination. → `pruefteil`-Feld befüllen + Org-pruefteil-Check im Generator-Endpoint.
- ⬜ **Mappe-Slots 1b: QB3=0, QB4/QB5 statt QB3 [API-Beleg bestätigt, ×3 kumuliert R2+R6]** [Fischer, API] — `/api/mappe/slots` für 1b-Org: QB1=6, QB2=3, QB4=4, QB5=21 Slots — QB3=0. QB3 = QM+Hygiene (13 Catalog-Items, Kern-Prüfbereich 1b). QB4/QB5 existieren in 1b nicht.

**P2 — neu**
- ⬜ **Mappe-Checkliste „Offene Punkte" 1a-kontaminiert [neu, visuell]** [Fischer, visuell] — Seite 2 der Mappe listet QB1: „Risikoassessments (Sturz, Dekubitus, Ernährung, Schmerz)" (klinisch/1a) und QB2: „FEM-Dokumentation inkl. richterlichem Beschluss" (in 1b kein eigenständiges Pflichtdokument). Statische Checkliste ohne pruefteil-Filter. → 1b-spezifische Checkliste: QB1 = Betreuungsanamnese/Risiken in Alltagssituation, QB2 = Angehörigen-Dokumentation/Gewaltschutz, QB3 = QM-Nachweise/Hygieneplan.
- ⬜ **Report-Seite 1 ohne QB-Überblick [×3 kumuliert R3+R5+R6]** [Fischer, visuell] — Bei 100 % Bearbeitungsstand: Seite 1 = Stats-Zeile + Hinweis-Box + ~75 % Weißraum. QB-Ampeltabelle und Top-Lücken erst ab Seite 2. Nutzloser Einstieg für MD-Vorbereitung. → QB-Ampeltabelle (QB1/QB2/QB3 mit Farbe) + Top-3 Lücken auf Seite 1.
- ⬜ **Kein Dokument-Generator-CTA bei C/nein-Lücke [neu]** [Fischer] — Dashboard-Lückenliste und Report nennen Nachweise (gut), aber kein direkter „Dokument erzeugen"-Link bei Gap. Konversionslücke zwischen Lücken-Erkennung und Lösung. → Gap-Item-Karte: Button „[Vorlage erzeugen →]" wenn passendes Template existiert.

**P3 — Schärfungen**
- ⬜ **Dashboard-Lückenliste ohne QB-Farbbadge [×2 kumuliert R5+R6]** [Fischer, visuell] — Lücken-Karten zeigen Präfix „QB1/QB3" aber ohne Farbe/Badge. Schwer unterscheidbar bei schnellem Scan.
- ⬜ **IK/Adresse Placeholder in Mappe [×3 kumuliert R2+R4+R6]** [Fischer, visuell] — Deckblatt: „[bitte im Org-Profil eintragen]". Onboarding fragt Adresse/Tel nicht ab.

**Fragen-/Antwort-Design (1b-Querschnitt, neu)**
- ⬜ **QB1.4.3 1b: tätigkeitsbezogen statt dokumentenbasiert** [Fischer] — „Erfolgt eine Unterstützung …" → selbstbelastend. Vorschlag: „Sind Betreuungsangebote individuell geplant und in der Betreuungsverlaufsdokumentation nachvollziehbar?" (Nachweis-Anker).
- ⬜ **QB3.3.4 1b: kein Dokument-CTA bei nein [Fischer, Schärfung Aydin+Nowak]** — „genügend Zeit" = normativ undefiniert, ehrliches Nein dokumentiert Unterversorgung [×3 Tester bestätigen]. Vorschlag: „Ist zeitlicher Umfang der Leitungsaufgaben in Stellenbeschreibung/Dienstplan geregelt (dokumentierbar)?" + nein → CTA „Stellenbeschreibung erzeugen".

---

## Runde 6 — neue Befunde (Wettbewerbs-Benchmark, Lang R6-1, 2026-05-24)

**P1 — Schärfungen (neue Belege)**
- ⬜ **Report-PDF Seite 1 ~75% Weißraum** [Lang, visuell, ×9 kumuliert] — Auch bei 100% Bearbeitungsstand + 14 Gaps (QB1: 2×C, QB2: 7×C, QB5: 5×nein) zeigt Seite 1 nur Header + Hinweis-Box + Stats-Zeile, dann Leerraum. Gaps sind auf Seiten 2–7 verteilt, aber Seite 1 hat keine QB-Ampeltabelle / Top-Lücken-Übersicht. Für MD-Vorbereitung und Berater-Use-Case inakzeptabel. Schärft R2/R3/R5. **Dringend.**
- ⬜ **Stiller Overwrite = Datenverlust** [Lang, API, ×4 kumuliert] — Bestätigt: `POST /generator/generate` mit `template_id=qm_handbuch` → neue Doc-ID 137, alte ID 124 = 404. Kein Confirm, kein Versioning. Schärft R4-Befund mit neuem Beleg.
- ⬜ **QB-Deep-Link `/readiness/{token}/qb/{QB_KEY}` = 404** [×5 kumuliert, R3→P1] — weiterhin nicht behoben, Browser-Back bricht Wizard.

**P2 — neu**
- ⬜ **Kein CSV/Excel-Gap-Export** [Lang, API] — `GET /api/readiness/assessments/{id}/gaps.csv` → 404. Berater-Workflow (Excel-Arbeitsgrundlage für Kunden) bricht. Assessment hat 14 Gaps, alle sauber via `/gaps` abrufbar, aber kein Export. → CSV mit qb_key, item_code, text, status, note, evidence_hint.
- ⬜ **Kein Dokument-Detail/Vorschau-Route** [Lang, URL, ×2 kumuliert] — `/dokumente/{id}` → 404; bestätigt R4-Befund.

**P3 — Schärfungen**
- ⬜ **IK/Adresse Placeholder** [Lang, ×4 kumuliert] — IK-Nummer optional im Onboarding, aber nicht abgefragt → `null` → `[bitte im Org-Profil eintragen]` im Mappe-Deckblatt. Onboarding fragt keine Adresse/Telefon ab.
- ⬜ **`?tab=organisation` Deep-Link kaputt** [×5 kumuliert → Priorität anheben auf P2].

**Wettbewerbs-Benchmark (neu)**
- ⬜ **Fehlende Dokumentenlenkung vs. orgavision** [Lang] — Kein Freigabe-Workflow (Autor→Prüfer→Freigeber), kein Mitarbeiter-Kenntnisnahme-Tracking, kein Revisions-Fälligkeits-Reminder, kein visueller Versions-Diff. QPR ist kein orgavision-Ersatz. USP: strukturierter MD-Gap-Check + Dokumentgenerierung in einem Tool — einzigartig am Markt. Positionierung: Ergänzungs-Tool 3–6 Monate vor MD, nicht laufendes QM-System. → CSV-Export + Maßnahmen-Verfolgung wären nächste Schritte für Berater-Tauglichkeit.

**Fragen-/Antwort-Design (Querschnitt, 1a)**
- ⬜ **QB5.1.1 `binaer`: „geeignete Maßnahmen" undefiniert** [Lang, schärft Pohl R5] — Vorschlag: Mehrfachauswahl konkreter Instrumente (Fallbesprechung/Begehung/Audit/CIRS/keine) statt subjektiver ja/nein-Selbstbewertung.
- ⬜ **QB5.2.2 `binaer`: Konformität ohne Datum-/Prüfnachweis** [Lang, schärft Pohl R5] — Vorschlag: „Wurde Hygieneplan in letzten 2 Jahren an KRINKO/RKI geprüft?" + Datumsfeld (Pflicht bei ja).

---

## Redesign-Input: Fragen-/Antwort-Design (Material für die große Umgestaltung)

> Sammelstelle für das Inhaber-Kern-Anliegen (Konzept: `docs/qpr-readiness-redesign-konzept.md`).
> ALLE Tester ab R5 bestätigen die These: generische ABCD-/ja-nein-Selbsteinschätzung ist
> selbst-belastend & subjektiv → systematische „Ja"-Verzerrung. Unten konkrete Item-Beispiele
> mit objektiver, dokumentenbasierter, fragenspezifischer Neuformulierung → direkt für Phase 2
> (QB-Inhalts-Rewrite) verwendbar.

| Item | Heute (problematisch) | Objektiv & fragenspezifisch (Vorschlag) |
|---|---|---|
| QB1.1 (161) | Doppelfrage, subjektiv [Vogt] | splitten: „Nutzen Sie ein Standardformular?" + „Werden auch Ressourcen (nicht nur Defizite) erfasst?" |
| QB1.2.1 | „Risiken erfasst & bedient? A/B/C/D" [Brandt-Pilot] | „Wie halten Sie Risiken fest?" → Formular / formlos / mündlich / kein Vorgehen (→ Vorlage) |
| QB2.5.1 | „Körperpflege durchgeführt? ja/nein" [Nowak] | „Wie vollständig sind die Einsätze dokumentiert?" (Nachweis-Anker statt Selbstvorwurf) |
| QB4.2 (228) | Suggestiv „Wie wurde reagiert?" ohne „keine Anzeichen" [Vogt] | „Gab es Anzeichen?" Ja/Nein/Unklar → Freitext nur bei Ja/Unklar |
| QB5.1.1 | „geeignete Maßnahmen? (geeignet undefiniert)" [Pohl] | „Welche dokumentierte QM-Maßnahme nutzen Sie?" Fallbespr./Begehung/Audit/keine |
| QB5.2.2 | „konform mit KRINKO? ja/nein" [Pohl] | „Hygieneplan in letzten 2 J. an KRINKO/RKI geprüft/aktualisiert? (Datum)" |
| QB5.3.4 / QB3.3.4 | „PDL/MA genügend Zeit?" subjektiv [Nowak, Aydin] | „Liegt eine Stellenbeschreibung/Stundenregelung für die Leitung vor?" |
| QB3.1.1 | „geeignete QM-Maßnahmen?" unspezifisch [Aydin] | Checkliste konkreter Instrumente (Fallbesprechungsprotokoll, internes Audit) |
| QB1.4.3 (1b) | „Erfolgt eine Unterstützung …?" tätigkeitsbezogen [Fischer] | „Sind Betreuungsangebote individuell geplant und in der Betreuungsverlaufsdokumentation nachvollziehbar?" (Nachweis-Anker) |
| QB3.3.4 (1b) | „genügend Zeit?" normativ undefiniert [Fischer, ×3 Tester] | „Ist zeitlicher Umfang der Leitungsaufgaben in Stellenbeschreibung/Dienstplan geregelt?" + nein → CTA „Stellenbeschreibung erzeugen" |
| alle 63 ABCD | generische Stufen [Brandt] | je Frage eigene faktische Optionen; Signal vom System abgeleitet, nicht selbst benotet |
| QB5.1.1 (230) | „geeignete Maßnahmen?" undefiniert [Lang, Pohl ×2] | Mehrfachauswahl: Fallbesprechung (Protokoll?) / Begehung / Audit / CIRS / keine → nachweis-basiert |
| QB5.2.2 (236) | „konform mit KRINKO?" ja/nein ohne Datum [Lang, Pohl ×2] | „In letzten 2 J. an KRINKO/RKI geprüft?" + Pflicht-Datumsfeld bei ja |

**Muster:** jede „Lücke"-Option ist neutral formuliert und triggert eine Vorlage/Prozess-Hilfe statt eines Schuldeingeständnisses.

**Wichtigste Konversionslücke (R6, mehrfach belegt — Lang/Fischer/Osei):** Wenn eine Antwort eine Lücke offenbart (heute C/D/nein), fehlt der **inline-CTA „passende Vorlage jetzt erzeugen"** direkt im Wizard. Genau diese „Antwort offenbart Bedarf → Ein-Klick-Vorlage → Item wird belegt"-Schleife ist im Redesign der zentrale Mehrwert ggü. statischen Vorlagenpaketen/ERP-QM — und der stärkste „80 € wert"-Hebel.

## Offene Hypothesen / zu vertiefen
- First-Run ohne Guided Onboarding → Abbruchrate? A/B-Test Welcome-Modal vs. kein Modal.
- Sparse-Report (<20 %): Mindest-Content (Gap-Top-10) ODER Report-Lock bis Schwelle — welches besser?
- QB2-Leistungsbereich-Filter: Wizard-Selektion vs. automatische Konto-Toggle-Übernahme — was ist skalierbarer?
- D-Befund als K.O.-Kriterium: Sofort-Alarm bei D-Antwort (Dashboard-Banner, Hervorhebung Gap-Liste)?
- QB-Trennung Ergebnisqualität (QB1–QB3) vs. QM/Hygiene (QB5) — separate Ampeln sinnvoll?
- QB-URL-Sync: `?qb=QB3` im Browser → direkter Einstieg in QB — nötig für Power-User/Bookmarks/Shared-Links.
- **Berater-Use-Case (R6-Lang):** QPR als „MD-Sprint-Tool" für QM-Berater positionieren? Berater setzt orgavision für laufendes QM + QPR 3–6 Monate vor Prüfung → Doppel-Kundenbeziehung. CSV-Export + Maßnahmen-Tracking wäre Schlüssel-Feature dafür.
- **Freigabe-Workflow:** Reicht ein einfacher 2-Klick-Prozess (Ersteller → Freigeber) um Berater-Anforderung zu erfüllen, oder braucht es volles orgavision-ähnliches 4-stufiges Workflow?

---

## Runde 6 — neue Befunde (Wettbewerbs-Benchmark, Reuter R6-3, 2026-05-24)

**Kontext:** Persona Sabine Reuter, Inhaberin, hat Word-QM-Vorlagenpaket Pflege-Verlag (~200–400 €, einmalig). Bewertet QPR-2026 (80 €/Mt × 24 Mt = 1.920 €) auf Mehrwert. would_recommend=6/10, worth_80eur=bedingt ja (HEART: 3/3/3/3/4).

**P2 — neu**
- ⬜ **1a-Deckblatt „§ 71 Abs. 1 SGB XI" fachlich ungenau** [Reuter, visuell] — Prüfungsmappe 1a trägt `Teil 1a — Ambulanter Pflegedienst (§ 71 Abs. 1 SGB XI)`. § 71 Abs. 1 definiert Pflegeeinrichtungen allgemein, kein Prüfteilbezug. MD-relevante Norm: § 114 SGB XI. *(R4 meldete § 36 für 1b-Deckblatt — beides separate Fehler.)* → Deckblatt pruefteil-abhängig + korrekte §-Referenz.
- ⬜ **Score=1.0 + Ampel=rot bei 0 Gaps — nicht erklärt** [Reuter, API+Frontend] — 100 % beantwortet, 0 Gaps, QB5 grün, QB1/QB3 gelb, QB2 rot → overall_ampel=rot. Kein Erklärtext im Dashboard/Report warum QB2-ABCD die Gesamtampel treibt. → Tooltip/Erklärbox „Ampel-Logik: ABCD-Qualitätsampel basiert auf Antwortverteilung, nicht auf Vollständigkeit".

**P1 — Schärfung (neue Evidenz)**
- ⬜ **Report-PDF auch bei 100 % Bearbeitungsstand: nur Stats-Zeile + Weißraum** [Reuter, visuell, ×5 kumuliert R2/R3/R4/R5/R6] — Jetzt auch bei 69/69 beantwortet bestätigt: kein QB-Überblick, keine Stärken, kein Handlungsplan. Das wäre der stärkste Differenzierungsvorteil gegenüber Word-Paket — bleibt ungenutzt. Fix: QB-Ampeltabelle + Top-5-Stärken + 3 Handlungsempfehlungen auf Seite 1 ab erstem beantworteten QB.

**Fragen-/Antwort-Design (Wettbewerbs-Benchmark-Perspektive)**
- ⬜ **ABCD-Skala systematisch selbstbelastend: untergräbt Ehrlichkeit der 63 Items** [Reuter] — C/D-Wahl = dokumentiertes Einrichtungsversagen → Bias zu A/B. Schärft R5-Befunde. Pilot-Items für objektiv-dokumentenbasierte Neuformulierung: QB1.1.1 „Verwenden Sie ein einheitliches Aufnahme-Formular?" (Ja/Vorhanden nicht einheitlich/Kein Formular) statt „Wird strukturiert vorgegangen?"
- ⬜ **Fehlender Pfad C/D → Template-Link im Readiness-Wizard** [Reuter] — Gap-Liste zeigt Nachweis-Vorschläge, aber aus dem Wizard heraus kein Direkt-Link zum Dokument-Generator. Wäre entscheidender Vorteil vs. Word-Paket.

**Wettbewerbs-Benchmark — Erkenntnisse (nicht als Bugs, für Produkt-Positionierung)**
- Echter Mehrwert vs. Word-Paket: Readiness-Logik (QB-Ampeln, Gap→Mappe-Slot), Versions-Tracking, Mappe-Bündelung für MD
- Kommunizierter Mehrwert mangelhaft: IK/Adresse-Platzhalter auf Deckblatt, leerer Report, rote Ampel ohne Erklärung — alles kommuniziert **weniger** Professionalität als ein selbst befülltes Word-Dokument
- Preis-Rechtfertigung (1.920 € vs. 400 €): braucht aktive Update-Benachrichtigungen bei Standardänderungen + befüllte (nicht leere) Vorlagen + Nachweis-Verlinkung Frage → Dokument → MD-Prüfpunkt

---

## Runde 6 — neue Befunde (Wettbewerbs-Benchmark, Weber R6-2 MediFox/Vivendi, 2026-05-24)

**Kontext:** Thomas Weber, PDL, täglich MediFox ambulant + Connext Vivendi. Bewertet ob QPR-2026 Doppelarbeit schafft oder echten QPR-spezifischen Mehrwert liefert. would_recommend=6/10, worth_80eur=nein (aktuell) → ja bei funktionierendem Import. HEART: 3/3/4/3/4.

**P1 — neu**
- ⬜ **Kein funktionierender MediFox/Vivendi-Spaltenprofil-Import** [Weber] — `vendor_import.py` listet `medifox`/`vivendi` als Vendoren, aber alle auf gleichem `_GENERIC_RULES`. Echter MediFox-Export hat Spalten „Einrichtungsbezeichnung", „IK-Nr.", „PDL-Name" → nicht erkannt. `street`/`zip`/`city` aus Org-Schema fehlen komplett. Folge: Mappe-Deckblatt leer. **Kernproblem für Integration.** Fix: echte MediFox/Vivendi-Spalten-Profile + Adressfelder ins Org-Schema.

**P2 — neu**
- ⬜ **Kein Gap-CSV-Export** [Weber] — `/api/readiness/assessments/{token}/gaps.csv` → 404. MediFox-PDLs wollen Gap-Liste als Excel-Arbeitsliste (Maßnahmen, Fälligkeit, Verantwortung). Standard bei Pflegesoftware-Berichten, fehlt bei QPR-2026 komplett.
- ⬜ **PATCH /assessments fehlt** [Weber, ×4 kumuliert mit R3] — `PATCH .../assessments/{token}` → 405. PDLs benennen parallele Checks (Probelauf / Echtecheck). Assessment bleibt anonym.
- ⬜ **Mappe-Deckblatt IK/Adresse leer** [Weber, visuell, ×5 kumuliert R2/R4/R6] — `[bitte im Org-Profil eintragen]` für IK + Anschrift sichtbar. Folge fehlender Adressfelder im Org-Schema + nicht-funktionierender Import. Schärft R2/R4-Befund.

**Fragen-/Antwort-Design (MediFox-Kontrast)**
- ⬜ **ABCD ohne Nachweis-Anker — kein Beleg für MD** [Weber] — MediFox leitet Qualitätssignale aus Handlungsdaten ab; QPR-2026 fragt Selbsteinschätzung ohne Dokumenten-Referenz. Vorschlag QB1.2.2: „Liegt für jeden Risikoklienten ein datiertes Risikoassessment vor?" + Dropdown wo dokumentiert (Software/Papier/fehlt). Schärft R5-Befunde.

## Runde 6 — neue Befunde (Wettbewerbs-Benchmark, Osei R6-5, 2026-05-24)

**Kontext:** Frank Osei, Pflege-Berater/Auditor, kennt orgavision/MediFox/Vivendi/Vorlagenpakete. Bewertet strategische Marktposition. would_recommend=6/10, worth_80eur=nein (aktuell, ja nach Bugfixes). HEART: 3/3/4/3/3.

**P1 — Schärfung (neue Evidenz)**
- ⬜ **Report-PDF blank bei 100 % Bearbeitungsstand (69/69)** [Osei, visuell, ×9 kumuliert] — Jetzt auch bei vollem Assessment bestätigt: nur Header + Stats-Zeile + Disclaimer-Box + 70 % Weißraum. Kein QB-Ampel-Überblick, keine Top-Stärken, kein Handlungsplan. Report ist nicht brauchbar für Berater-Präsentation bei Trägern. DRINGEND.
- ⬜ **Score 1.0 + Ampel rot — inkonsistente Kommunikation für externe Berater/Träger** [Osei, visuell] — „1.0" = 100 % signalisiert Perfektion, „rot" = Gefahr; Kombination zerstört Vertrauen bei Träger-Präsentation. Score misst Bearbeitungsstand, Ampel misst schlechtesten Befund — kein Tooltip trennt beides. → Klare Trennung: Fortschrittsanzeige PLUS Qualitäts-Ampel; Tooltip-Erklärung in Dashboard-Kachel.

**P2 — neu**
- ⬜ **Kein Berater-/Multi-Org-Modus** [Osei] — Berater mit N Kunden-Orgs müssen separate Accounts anlegen; kein Übersichts-Dashboard, kein White-Label/Berater-Lizenz-Tier erkennbar. Strategische Lücke gegenüber orgavision (Multi-Standort).
- ⬜ **Preis/Laufzeit nicht in App sichtbar** [Osei] — 80 €/Mt + 24 Mt nirgends im Tool (kein Screenshot-Beleg für Träger-Gespräch möglich). → Abo-Tab: aktiver Plan + Laufzeit + Gesamtkosten prominent.

**P3 — neu**
- ⬜ **Kein Benchmark-Vergleichswert** [Osei] — Dashboard zeigt eigene Scores, keine anonymisierte Peergroup. Wäre starkes Differenzierungsmerkmal vs. Vorlagenpakete.

**Wettbewerbs-Benchmark — konsolidierte Erkenntnisse (R6, alle Tester)**
- **USP real + verteidigbar:** Kein Wettbewerber bietet QPR-2026-spezifischen Self-Check + KI-Generator als Standalone-SaaS. MediFox/Vivendi = ERP-gebunden; orgavision = Generalist; Vorlagenpakete = statisch.
- **Größte strategische Lücke:** Kein Integrations-Anker in Pflegedokumentationssysteme → Doppelarbeit; CSV-Import/API-Schnittstelle (MediFox, Vivendi) mittelfristig kritisch.
- **Preis-Einwand „BAD-Handbuch 149 € vs. 1.920 € Gesamtabo":** Gegenargument Generator-Wert (8–12h Doku-Erstellung @ 30 €/h = 240–360 € Wert Stunde 1) muss im Onboarding kommuniziert werden.
- **Fragen-Design:** Struktur QPR-korrekt, aber Selbsteinschätzungs-Bias systematisch; Reformulierung auf Beleg-Check-Logik würde Glaubwürdigkeit vs. MediFox/Vivendi stärken.

**Fragen-/Antwort-Design**
- ⬜ **QB1.2.1: „Wurden offenkundige Risiken erkannt?" → dokumentenbasiert** [Osei] — Vorschlag: „Liegt für jeden Klienten ein ausgefülltes Risikoassessment in der Akte vor?" + Optionen: Ja, alle / Ja, die meisten / Lückenhaft / Nicht systematisch → Nachweis-Anker statt Selbstbenotung.
- ⬜ **QB5.1.1: „geeignete Maßnahmen" undefiniert** [Osei] — Vorschlag: Checkbox-Auswahl konkreter QM-Instrumente (Fallbesprechung-Protokoll / Pflegevisite / CIRS / externe Audits) + QPR-2026 leitet ABCD aus Auswahl ab statt Selbstbenotung. Schärft Pohl/Aydin-Befunde.

---

## Runde 7 — neue Befunde (Neue Use-Cases, Kessler R7-2 AKI-WG, 2026-05-24)

**Kontext:** Jan Kessler, Leitung IntensivCare WG (AKI-Spezial), `offers_aki=true`, `offers_phkp=true`. HEART 4/3/3/3/3. would_recommend=7/10, worth_80eur=bedingt ja.

**Positiv (Markt-Signale — kein Bug):**
- AKI-Aufnahmedokumentation (5 Seiten): Beatmungsparameter vollständig (AF, Vt, PEEP, FiO2, I:E, SpO2-Ziel, Alarmgrenzen), Weaning/SBT als Pflichtfeld, Trachealkanülen-/Sekretmgmt, Notfallausstattung, Schweigepflichtentbindung für Gerätedienst — klinisch valide, am SaaS-Markt einzigartig.
- pHKP-Krisenplan: 3-stufig korrekt (Frühwarnzeichen → Deeskalation → akute Gefährdung), HKP-RL 27a korrekt.
- QB3.2 (8 AKI-Items): MD-kalibrierte Helptexte, §37c + §132l + AKI-RL korrekt referenziert.
- Report S.1 zeigt QB-Überblick-Tabelle — Verbesserung vs. R6 bestätigt [positiv].

**P1 — NEU**
- ⬜ **AKI/pHKP-Dokumente ohne dedizierte Mappe-Slots [Kessler R7-2, schärft Brandt R4, ×2 kumuliert]** — `slot_key=null` für alle 6 Templates → Catch-All `qb3.aerztl_verordnungen` (Slot-Titel semantisch falsch für Notfall-/Krisenplan). Mappe-Checkliste zeigt keine AKI-Pflichtbelege (§132l-Vertrag, Beatmungsprotokoll, Gerätewartung/MPBetreibV, Weaningpotenzial-Dok). Vollständigkeitsprüfung für AKI-Dienst faktisch unmöglich. → Dedizierte Slots: `qb3.aki_aufnahme`, `qb3.aki_risikoplan`, `qb3.aki_beatmungsprotokoll` (Upload), `qb3.phkp_aufnahme`, `qb3.phkp_krisenplan`.

**P2 — NEU**
- ⬜ **Keine MPBetreibV-/Gerätewartungs-Frage im AKI-Readiness-Check [Kessler R7-2]** — QB3.2.6 nennt Geräte im Helptext, aber kein dediziertes Item für §6 MPBetreibV-Wartungsnachweis. Primärer MD-Prüfpunkt bei AKI. → Item: „Liegt aktueller Wartungsnachweis des Beatmungsgeräts vor? (Datum dokumentierbar)"
- ⬜ **Kein Beatmungsprotokoll-Template im Generator [Kessler R7-2]** — Täglich-Verlaufsprotokolle (AF, SpO2, Vt, PEEP, Beatmungsstunden) fehlen. Wichtigstes AKI-Arbeitsdokument. → Template `aki_beatmungsprotokoll`.
- ⬜ **Kein §132l-Vertragsnachweis-Slot [Kessler R7-2]** — Versorgungsvertrag-Pflichtnachweis fehlt als Slot und Checklisten-Punkt. → `qb3.aki_versorgungsvertrag`.
- ⬜ **Mappe-Checkliste nicht AKI-gefiltert [Kessler R7-2, schärft R4-Brandt]** — bei `offers_aki=true` generische QB3-Checkliste statt AKI-spezifischer. → org-spezifisches Rendering.
- ⬜ **QB3.2/QB3.3 Sub-Sektionen nicht navigierbar [Kessler R7-2]** — HKP/AKI/pHKP-Trennung nur im Score sichtbar, kein Direkt-Einstieg. → QB3-Unterchips oder Sub-Navigationsebene.

**P2 — Fragen-/Antwort-Design (AKI-spezifisch)**
- ⬜ **QB3.2.3 ABCD ohne Beatmungsnachweis-Anker [Kessler R7-2]** — „AKI verordnungsgemäß?" ohne Doku-Referenz → starke A-Verzerrung. Vorschlag: „Beatmungsparameter täglich mit Verordnung abgeglichen? (Nachweis vorhanden/lückenhaft/nein)" + CTA Beatmungsprotokoll-Template bei lückenhaft/nein.
- ⬜ **QB3.2.1 Weaning-Item ohne Template-CTA [Kessler R7-2]** — Weaningpotenzial im Helptext, kein inline-Verweis auf AKI-Aufnahmedoku-Template bei B/C-Antwort.
- ⬜ **Keine AKI-Qualifikationsfrage [Kessler R7-2]** — Kein Item „Haben alle beatmenden PK die AKI-Fachweiterbildung?" — K.O.-Kriterium bei AKI-MD-Prüfung.

**P3**
- ⬜ **Mappe-TOC-Label AKI-Dokumente als „Formular / Nachweis" falsch [Kessler R7-2, schärft R4]** — `type_label` aus Template-Definition wird ignoriert; AKI-Risiko- und Notfallplan ≠ Formular.

---

## Runde 7 — neue Befunde (Neue Use-Cases/Marktsegmente, Reimann R7-5 Verband/Genossenschaft, 2026-05-24)

**Kontext:** Olaf Reimann, Referent Pflegeverband Mitte e.V. (~200 Mitgliedsdienste 1b). HEART: 3/3/4/3/4, would_recommend=5/10, worth_80eur=nein (Mengenlizenz fehlt).

**Positiv-Befunde (Bugs behoben — NICHT mehr melden)**
- ✅ **Template-Pruefteil-Filter:** `fem_dokumentation`/`pflegeanamnese`/`sturzprotokoll` für 1b-Org → HTTP 403 mit klarer Meldung. R2/R3/R6-Befund behoben.
- ✅ **CSV-Gap-Export:** `GET /api/readiness/assessments/{id}/gaps.csv` → 200, sauber formatiertes CSV. R3/R6-P2-Befund behoben.
- ✅ **Report Seite 1 vollständig:** QB-Überblick + Top-Lücken auf Seite 1, kein Weißraum. R2–R6 P1-Befund behoben.
- ✅ **Assessment-Titel greift:** `title` in Report + Dashboard korrekt.

**P1 — weiterhin offen / Schärfungen**
- ⬜ **Mappe-Deckblatt § 71 statt § 36 für 1b [×4 kumuliert R4+R6+R7, Textextraktion bestätigt]** [Reimann] — Mappe-Text: „§ 71 Abs. 1a SGB XI" statt § 36. Blockiert Verbandsempfehlung.
- ⬜ **Mappe-Checkliste QB2: „FEM-Dokumentation" für 1b [neu, visuell]** [Reimann] — Seite 2 listet FEM-Dokumentation (1a-Pflichtdokument) unter QB2 für 1b-Dienste. Statische Checkliste ohne pruefteil-Filter. → 1b-spezifische Checkliste (QB2 = Angehörigen-Doku, Gewaltschutz).
- ⬜ **Mappe-Slots: QB3=0, QB4/QB5 für 1b [×4 kumuliert]** [Reimann, API] — QB1=6, QB2=3, QB4=4, QB5=21 — QB3=0.
- ⬜ **PATCH /assessments → 405 [×4 kumuliert R3-R7]** — Rename nicht möglich.
- ⬜ **QB-Deep-Link → 404 [×6 kumuliert, P1]** — weiterhin nicht behoben.

**P1 — neu: Kein Verbands/Reseller-Modell**
- ⬜ **Kein Reseller-/Mengenlizenz-Tier [neu, strukturell]** [Reimann] — `/api/reseller`, `/api/org/sub-orgs` → 404. Kein Gruppenpreis, kein Admin-Login für Verbandsverwaltung. Blockiert B2B2B-Segment. → Roadmap: Reseller-MVP + Mengenlizenz-Staffel.
- ⬜ **Kein White-Label [neu]** [Reimann] — Kein Verbands-/Trägerlogo auf Mappe/Report. K.O.-Kriterium für Genossenschaftsvertrieb.
- ⬜ **Kein Cross-Org-Reporting [neu]** [Reimann] — Verband kann Vorbereitungsstand seiner Mitgliedsdienste nicht aggregiert sehen.

**P2 — Schärfungen**
- ⬜ **IK/Adresse Placeholder [×5 kumuliert]** — 200 leere Deckblätter beim Verbands-Onboarding.
- ⬜ **Score 1.0 + Ampel rot ohne Tooltip-Erklärung [×3 kumuliert]** — Für Verbandspräsentation nicht kommunizierbar.

**Fragen-/Antwort-Design (1b, Verbands-Perspektive)**
- ⬜ **QB1.4.3 (ID 254): tätigkeitsbezogen, nicht nachweisbasiert [Schärfung Fischer, ×2]** [Reimann] — Vorschlag: „Sind individuelle Betreuungsangebote in der Betreuungsverlaufsdokumentation festgehalten und quartalsweise evaluiert?" + nein → CTA „Betreuungsplanung erzeugen".
- ⬜ **QB3.3.4 (ID 272): „genügend Zeit" normativ undefiniert [×4 Tester, R5+R6+R7]** [Reimann] — Vorschlag: „Ist der zeitliche Umfang der Leitungsaufgaben in einer Stellenbeschreibung oder im Dienstplan geregelt?" + nein → CTA „Stellenbeschreibung erzeugen".

---

## Runde 8 — neue Befunde (Emotion/Trust/Conversion, 5 Tester konsolidiert, 2026-05-24)

**Kontext:** QMB/Berater/skeptische Inhaberin/Power-User/Conversion-Tester (Level 4). HEART-Schnitt 2.6/3.0/3.4/3.6/1.8, would_recommend 4.2/10, worth_80eur 0% — stark gedrückt durch den P0 (Bestandsaufnahme down). Erste Runde, in der das Redesign live getestet werden konnte → **Konzept einhellig gelobt**, aber auf Prod nicht erreichbar.

**Positiv bestätigt (nicht erneut melden)**
- ✅ **Onboarding Preis/Laufzeit sichtbar** — Schritt 2 zeigt „14 Tage kostenlos, danach 80 €/Mt (netto), 24 Monate Mindestlaufzeit" + AGB-Link. R2-Befund behoben.
- ✅ **Impressum/Datenschutz/AGB + Anbieter im Onboarding** — Footer des Onboarding-Formulars korrekt. R2-Befund behoben.
- ✅ **First-Run-Welcome** — Dashboard zeigt 3-Schritte-Karte. R2-Befund behoben.
- ✅ **Report-PDF Seite 1 vollständig** — QB-Übersicht + offene Punkte auf Seite 1 (auch bei 0%-Bearbeitungsstand). R2–R6-P1 behoben.
- ✅ **Konto-Tab `?tab=recht` Deep-Link** — Screenshot bestätigt: Tab korrekt angesprungen. R2/R3/R4/R5/R7-Befund behoben.
- ✅ **Daten-Export (Art. 20 DSGVO)** — `GET /api/org/export` → 200, vollständiger JSON-Export.
- ✅ **Org-Löschung** — Sektion vorhanden auf Recht-&-Daten-Tab.
- ✅ **AVV-Banner auf Konto** — `AvvGateBanner` sichtbar mit CTA-Link.

**P0 — NEU**
- 🔧 **Geführte Bestandsaufnahme HTTP 500 [×5, ALLE Tester, visuell+API]** — `GET /api/intake/assessments/{ref}/catalog` + `/plan` → HTTP 500, Frontend „Unbekannter Fehler". **ROOT CAUSE gefunden:** `.github/workflows/deploy.yml` rsyncte nur `apps/backend/app/`+`tests/`, NIE `migrations/` + `seed/` → Migration 0017 erreichte den Server-Build-Context nie → Intake-Tabellen fehlten → 500. (Mein früherer „verifiziert"-Check sah nur 401, weil die Auth-Dependency VOR dem Handler greift — der DB-Fehler kommt erst mit gültiger Session.) **FIX deployt in dieser Runde** (Commit `a9ceeeb`: ganzes `apps/backend/` syncen). Nach Deploy mit Auth re-verifizieren (Katalog → 200 + `migrated_item_count>0`).
- ⬜ **Impressum mit Platzhalter `[Straße] [PLZ] [Ort]` + „muss vor Go-live ergänzt werden" [R8-2/R8-3, visuell] — §5 TMG-Verstoß im Live-Betrieb.** Echte Anbieter-Anschrift (Fröhlich Dienste) nötig → nur durch Betreiber befüllbar. **Flag an Daniel.**

**P1 — NEU**
- ⬜ **AGB-Zustimmung per Click-to-Agree ohne Checkbox — Trust-Vorbehalt bei 24-Monate-Abo [R8-3]** — Onboarding Schritt 2: „Mit ‚Konto erstellen' stimmen Sie …" (text-xs, kaum sichtbar). Kein Ankreuz-Feld. Für abo-skeptische Inhaberinnen mit 24-Monats-Commitment suboptimal. → Checkbox oder Hinweis-Block auf text-sm aufwerten.
- ⬜ **AVV-Banner fehlt auf /dokumente [R8-3]** — `AvvGateBanner` nur in `konto/page.tsx` eingebunden (1 Stelle). Wer Dokumente generiert ohne Konto-Seite je zu besuchen, sieht keinen AVV-Hinweis. → `AvvGateBanner` in `dokumente/page.tsx` einbauen (3 Zeilen).

**P2 — NEU**
- ⬜ **Stammdaten-Import auf Tab „Recht & Daten" statt „Organisation" [R8-3, Schärfung R2, ×2]** — Konzeptionell falscher Tab; Import von Betriebsstammdaten ≠ Rechtliches. Suchkosten für Inhaberinnen.
- ⬜ **Datenlösch-Frist nach Kündigung nicht sichtbar [R8-3]** — AVV §6 enthält die Klausel, aber nur im Modal-Volltext. Sichtbarer Satz auf Recht-&-Daten-Seite fehlt. Wichtig für datenschutz-sensible Nutzerinnen.
- ⬜ **Kein „nach Testphase"-Hinweis im Onboarding [R8-3]** — „Die Diagnose bleibt dauerhaft kostenlos" unklar (gilt das auch nach Kündigung?). Satz „vor Ende der 14 Tage jederzeit kündbar" fehlt.

**Fragen-/Antwort-Design (Bestandsaufnahme — Konzeptbefund, API nicht erreichbar)**
- ⬜ **Neue Intake-Fragen in `/readiness/{ref}`-Ansicht noch ohne Nachweis-Anker [R8-3]** — QB1.1.1 „Wird der Informationssammlung strukturiert vorgegangen?", QB1.1.2 „Werden An-/Zugehörige befragt?" → Ja/Teilweise/Nein/entfällt (besser als ABCD), aber kein Satz „Ist das in der Pflegedokumentation nachvollziehbar?" Schärft R5–R7-Befunde zur nachweis-basierten Reformulierung. Konzeptuell: Signal-Labels „Gut aufgestellt / Im Aufbau / Wir unterstützen Sie" sind erheblicher Tone-Verbesserung gegenüber ABCD.
- ✅/Konzept bestätigt [R8-1/R8-4, aus YAML gelesen, da API down]: Intake-Inhalt QB1–5 ist „konsequent objektiv-deskriptiv, fragenspezifisch, Signal+Vorlage je Option". Positivbeispiele **QB5.1.1** (QM-Maßnahmen-Mehrfachauswahl statt „geeignet ja/nein") und **QB1.1.2** (Partizipation mit Doku-Stufen). Inhaber-Vision im Code erfüllt. Nachschärfung: QB2 **Progressive Disclosure** — bei `nz`/„nicht angeboten" Folgefragen ausblenden.

**Weitere Befunde R8-1/2/4/5 (konsolidiert)**
- ⬜ **Stiller Overwrite = Datenverlust [R8-4, ×6 kumuliert]** — Re-`POST /generator/generate` ersetzt Vorgänger lautlos (alte Doc-ID→404), kein Confirm/Versioning. Schärft R4 weiter.
- ⬜ **MassnahmenPlan-Sidebar: dokument-Aktion nur Text „Vorlage verfügbar", kein klickbarer Button [R8-4, P2]** — Conversion-Trigger fehlt in der Plan-Übersicht (Ein-Klick-CTA existiert nur im IntakeBlock). → Plan-Maßnahme mit „Vorlage erstellen →" verlinken.
- ⬜ **„Vollzugang buchen" nur E-Mail-Anfrage, kein Self-Service-Checkout [R8-5, P2]** — Conversion-Reibung am Trial-Ende.
- ⬜ **Mappe-Deckblatt 1a §-Angabe fachlich prüfen [R8-5, P2]** — Tester meldet „§ 71" statt vermuteter Prüfgrundlage „§ 114 SGB XI" (1a). Verifikation nötig (1b-§71-Abs.1a war korrekt).
- ⬜ **Dashboard zeigt „Dringendste Lücken" (rote Badges) zuerst → Überforderung [R8-1, P2, emotion]** — trotz entspanntem Begleittext erste Reaktion negativ. → Stärken/positiven Stand zuerst, Lücken danach.
- ⬜ **Assessment-Titel `null` → „Assessment: –", kein Rename (PATCH 405) [R8-1, ×7 kumuliert, P3]** — Dauerbefund.

---

## Neue Use-Case-Ideen
- Mischbetrieb 1a + 1b in einer Einrichtung — getrennte Mappe-Struktur je Prüfteil nötig.
- Wettbewerbs-Positioning: QPR-2026 als „QPR-spezifisches Ergänzungs-Tool" (nicht als MediFox-Ersatz) kommunizieren — Deckblatt + Marketing-Copy anpassen.
- MediFox/Vivendi-Stammdaten-Import (echter Spalten-Profil) als schnelles Conversion-Feature: beseitigt Doppeleingabe, entfernt leere Deckblatt-Platzhalter.
- Berater-Lizenz-Tier: 1 Account, N Kunden-Orgs, Übersichts-Dashboard → neues Marktsegment (Pflegeberatung, QMB-Dienstleister).
- Anonymisiertes Benchmarking (Peergroup-Vergleich) → Differenzierungsmerkmal vs. Vorlagenpakete.
- **SAPV/Palliativpflege — ca. 300 Dienste DE [R7-3 Engel]:** Erschließbar ohne eigenen pruefteil. Benötigt: 3 neue Katalog-Aspekte (Symptomkontrolle, Advance Care Planning, Trauerbegleitung) + 4 Templates (Symptomkontrollbogen, Finalphase-Protokoll, Mundpflege, Trauerprotokoll) + QB2.10-Filter für Palliativsituation. Aufwand: 2–3 Wochen.
- **Tagespflege (teilstationär) — ca. 3.200 Einrichtungen DE [R7-1 Sommer]:** Eigener QPR teilstationär (§41 SGB XI), separates MD-Prüfinstrument. Kein Überlapp mit QB3 (HKP). QB5+QB4 zu ~70 % übertragbar. Aufwand für pruefteil=„tp": 6–10 Wochen. Kurzfristig: Warnhinweis im Onboarding dass QPR-2026 nicht für Tagespflege ausgelegt ist.
- **Verbände/Genossenschaften (B2B2B) [R7-5 Reimann]:** Marktpotenzial erheblich (Bundesverbände, Caritas-/AWO-/DRK-Kreisverbände, Landesverbände mit je 50–500 Mitgliedsdiensten). Kritischer Pfad: Reseller-Tier (1 Admin, N Sub-Orgs), Mengenlizenz-Staffel, White-Label-Logo auf Mappe/Report. Cross-Org-Reporting (QB-Verteilung je Verband) als Peergroup-Feature. Aufwand Reseller-MVP: 4–6 Wochen.
- **AKI-Spezialtier/-Modul [R7-2 Kessler]:** AKI-WGs (hochpreisiges Segment, Tagessatz 400–600 €) als Marktsegment erschließbar. Basis-Fachtiefe vorhanden (QB3.2 korrekt, AKI-Aufnahmedoku klinisch valide). Blocker: fehlende dedizierte Mappe-Slots, Beatmungsprotokoll-Template, §132l-Slot, MPBetreibV-Item, AKI-Qualifikationsfrage. Bereitschaft to pay 80 €/Mt bestätigt.

## Runde 7 — neue Befunde (Neue Use-Cases/Marktsegmente, Sommer R7-1, 2026-05-24)

**Kontext:** Greta Sommer, Inhaberin Tagespflege Sonnenhof (18 Plätze, Demenz-Schwerpunkt). Testet ob QPR-2026 für teilstationäre Einrichtungen nutzbar ist. HEART: 3/3/4/3/2. would_recommend=4/10, worth_80eur=nein (für Tagespflege), ja (für ambulant wenn Bugs behoben).

**P0-konzeptuell — Tagespflege nicht kompatibel (neu)**
- ⬜ **Kein pruefteil „Tagespflege" — falscher Rechtsrahmen ab Onboarding** [Sommer, NEU] — Tagespflege-Inhaberin wählt zwangsweise pruefteil=1a. Deckblatt: „§ 71 Abs. 1 SGB XI" (ambulant). QPR teilstationär (§ 41 SGB XI) ist ein eigenes MDS-Instrument mit anderem Prüfkatalog, anderer Stichprobe, anderen Dokumentenerwartungen. Kein Mapping möglich. → Kurzfristig: Onboarding-Warnhinweis. Mittelfristig: pruefteil=„tp" mit QPR-teilstationär-Katalog (~50–60 Items, ~25 Mappe-Slots, ~15–20 Vorlagen).
- ⬜ **QB3 (HKP §132a SGB V) strukturell nicht auf Tagespflege anwendbar** [Sommer, NEU] — 4 QB3-Items (HKP-Verordnungserfüllung, §132a SGB V, 31 Maßnahmen) + 6 ambulant-klinische Mappe-Slots (Sturzprotokoll, Wunddoku, Behandlungspflege-LN, Arzt-Verordnungsblatt, Blutzuckerprotokoll, Medikamentenplan). Tagespflege erbringt keine HKP. Struktur macht Items für Tagespflege schlicht unsinnig.
- ⬜ **QM-Handbuch-Vorlage referenziert §§112-114 statt §41 SGB XI für Tagespflege** [Sommer, visuell, NEU] — Generierter Text nennt ambulante Rechtsgrundlagen. Templates kennen kein pruefteil. Beleg: doc138.png.

**Schärfungen**
- ⬜ **IK/Adresse Placeholder** [Sommer, ×6 kumuliert R2/R4/R5/R6/R7] — weiterhin leer. Prio: P1.
- ⬜ **Report-PDF Seite 1: QB-Überblick** [Sommer, ×1 positiv] — Bei diesem Testlauf mit 56/69 beantworteten Items erstmals QB-Ampeltabelle + Top-Lücken auf Seite 1 sichtbar. Möglicherweise behoben — bei sparse Data (<50%) weiter zu prüfen.
- ⬜ **QB5.3.4 „genügend Zeit" normativ undefiniert** [Sommer/Nowak/Aydin/Fischer, ×4 Tester] — Reformulierung dringend: „Ist zeitlicher Umfang der Leitungsaufgaben in Stellenbeschreibung geregelt?" + nein → CTA „Stellenbeschreibung erzeugen".

**Positiv (erstmalig bestätigt)**
- ✅ **(möglicherweise) Report-PDF Seite 1 verbessert** — QB-Ampeltabelle auf Seite 1 sichtbar [Sommer, prüfen ob bei <50% auch so]. Bitte bei nächstem sparse-Assessment verifizieren.
- CSV-Gap-Export `/gaps.csv` → funktioniert sauber (QB, Aspekt, Item, Status, Nachweis-Hinweis, Notiz).

---

## Runde 7 — neue Befunde (Neue Use-Cases/Marktsegmente, Engel R7-3 Palliativ/Hospiz, 2026-05-24)

**Kontext:** Ruth Engel, Koordinatorin Palliativpflege Lichtblick (SAPV-nah). Prüft Palliativ-/Hospiz-Eignung. HEART: 3/4/3/4/3. would_recommend=5/10, worth_80eur=nein (fehlende Palliativ-Spezifika).

**P2 — neu (Use-Case/Marktsegment)**
- ⬜ **QB2.10 (Selbstpflegekompetenz) strukturell nicht anwendbar in Palliativsituationen — erzeugt Schein-Lücken** [Engel, R7-3] — Alle 5 QB2.10-Items (Anleitungsplan, Methoden, Kompetenzentwicklung) sind im terminalen Stadium nicht indiziert. Korrekte C/entfällt-Antworten erscheinen im Dashboard als „Dringendste Lücken" — MD-Gutachter würde Sonderfall kennen, QPR-Nutzer nicht. → Filter-Option „Palliativsituation: QB2.10 entfällt" ODER erklärender Hinweistext in Ampel/Report. [neu]
- ⬜ **Kein Symptomkontroll-Assessment-Aspekt im Katalog** [Engel, R7-3] — Schmerz, Dyspnoe, Übelkeit, Angst sind die vier Hauptsymptome der Palliativpflege (S3-Leitlinie). QB1.2 „Risiken" und QB3.1 „HKP" decken das nur indirekt ab. Kein Item fragt explizit nach NRS/BESD/ESAS-Assessment, Symptomkontrollplan oder Eskalationsprotokoll. → Neuer Aspekt QB1.4 oder QB3.2 „Symptomkontrolle und Schmerzmanagement" (3–4 Items). [neu — größter Palliativ-Blinder Fleck]
- ⬜ **Advance Care Planning / Patientenverfügung — kein Katalogaspekt** [Engel, R7-3] — Sterbeort-Wunsch, Patientenverfügung (§ 1901a BGB), Vorsorgevollmacht sind MD-prüfungsrelevant und Kern jeder SAPV-Versorgung. QB4.1.2 „Feste Vereinbarungen" streift das peripher (freitext). → Freitext-Aspekt QB4.3 „Vorsorge und Letzte Wünsche" (2–3 Items). [neu]
- ⬜ **Angehörigenbegleitung ohne Trauer- und Hospizdienst-Nachweis** [Engel, R7-3] — QB4 erfasst Zusammenarbeit gut, aber aktive Trauerbegleitung, Seelsorge und Hospizdienst-Einbindung ist kein Prüfpunkt. → QB4.1.4 „Werden Entlastungs-/Trauerbegleitangebote aktiv vermittelt?" (freitext). [neu]
- ⬜ **4 Template-Gaps: Symptomkontrollbogen, Finalphase-Protokoll, Mundpflege-Protokoll, Trauerprotokoll** [Engel, R7-3] — Für vollständige Palliativ-Prüfungsmappe fehlen diese 4 Vorlagen komplett. Schmerzprotokoll und Anleitungsplan Angehörige vorhanden und inhaltlich gut (KI erkennt Palliativkontext). [neu]

**Fragen-/Antwort-Design (Palliativkontext)**
- ⬜ **QB2.6.2 ABCD „B = geringe Einschränkungen" bei palliativem Patientenwunsch (kein PEG)** [Engel] — Ethisch korrekter klinischer Entscheid wird als Defizit abgebildet. → Formulierung „dem Patientenwunsch entsprechend unterstützt, inkl. Ablehnungsrecht" + Helptext Palliativkontext. [neu, schärft ABCD-Bias-Befunde R5/R6]
- ⬜ **QB2.10.2–4 erzwingen C bei terminalen Patienten — Schein-Defizit** [Engel] — Exakte Ausprägung des allgemeinen ABCD-Selbstbelastungs-Befunds: In Palliativsituationen gibt es keine fachliche Grundlage für Selbstpflege-Förderungsplan. → Filter oder Ausnahme-Option. [schärft R5/R6-Befunde Pohl/Brandt/Nowak]

**Marktsegment-Einschätzung (neu)**
- SAPV/Palliativpflege in DE: ca. 300 ambulante Palliativdienste + SAPV-Netzwerkpartner. QPR-2026 mit 3 neuen Katalog-Aspekten + 4 Templates erschließbar — ohne eigenen pruefteil (anders als Tagespflege). Umsetzungsaufwand geschätzt 2–3 Wochen.

**Positiv (bestätigt)**
- ✅ **Report-PDF Seite 1 mit QB-Überblick auch bei 100% Bearbeitungsstand** [Engel, visuell] — Erstmals vollständige Verifikation: QB-Ampeltabelle (QB1 gelb, QB2 rot, QB3 grün, QB5 rot) + Top-Lücken auf Seite 1 vollständig sichtbar. R2–R6-Befund „Weißraum" scheint behoben. [P1-Bug als behoben markieren sobald 2× bestätigt]

---

## Runde 7 — neue Befunde (Neue Use-Cases/Marktsegmente, Hansen R7-4 Träger/Power, 2026-05-24)

**Kontext:** Birgit Hansen, QM-Leitung Pflegeverbund Nord gGmbH (5 ambulante Pflegedienste). Prüft Träger-/Multi-Standort-Use-Case. HEART: 2/3/3/3/1. would_recommend=3/10, worth_80eur=nein (für Träger).

**P1 — Träger-Blocker (neu, strukturell)**
- ⬜ **Multi-Standort-Tier vollständig fehlend — DB-fundamental** [Hansen, R7-4, API+visuell] — API-Beweis: kein `parent_org_id`/`group_id` im DB-Schema; `POST /api/org/switch` → 404; `GET /api/readiness/assessments?all=true` und `?org_id=N` liefern nur eigene Org; kein `/api/org/group`-Endpunkt. `traeger_name`-Feld ist reines Textfeld ohne DB-Relation. Visuell: kein Standorte-Tab, kein Verbund-Label, kein Org-Wechsel. Träger mit 5 Diensten: 5 separate Accounts, 5×80€/Mt, keine Gesamtsicht. → Erfordert DB-Migration (`parent_org_id`, `org_group`-Tabelle) + Org-Switch-Endpoint + Cross-Org-Assessments-View + Verbund-Dashboard. MVP-Konzept im R7-4-Bericht.
- ⬜ **`/konto/mitglieder` → 404** [Hansen, R7-4, visuell] — Konto-Seite zeigt Tab „Mitglieder" in Navigation, aber Next.js-Route `/konto/mitglieder` fehlt (404). `POST /api/org/members/invite` API funktioniert. 1-Zeilen-Route-Fix. [neu]

**P2 — Schärfungen**
- ⬜ **Member-Invite erfordert Passwort im Request-Body** [Hansen, R7-4, API] — `POST /api/org/members/invite` verlangt `password`-Feld (kein Invite-Token, keine E-Mail). Träger-Admin muss Passwörter für Mitarbeiter im Klartext übermitteln. → Echten Invite-Flow (Token + E-Mail) implementieren. [neu]
- ⬜ **Assessment-PATCH (Rename) 405** [Hansen, R7-4, ×5 kumuliert R3–R7] — `PATCH /api/readiness/assessments/{token}` → 405. Für Träger: parallele Checks pro Standort nicht benennbar.
- ⬜ **Report-Seite 1 bei 28% Bearbeitungsstand: QB-Tabelle leer** [Hansen, R7-4, visuell] — Bei 19/69 (28%) zeigt Seite 1 QB-Tabelle mit leerem „Handlungsbedarf?"-Label. Sommer R7-1 sah bei 56/69 korrekte Werte — Schwellenwert-Logik vermutet. → Schwelle dokumentieren oder Mindest-Content ab 1 Antwort.

**Positiv (neu bestätigt)**
- ✅ **gaps.csv HTTP 200** [Hansen, R7-4] — War R3/R5/R6 als 404 bekannt. Jetzt: korrektes CSV (QB; Aspekt-Code; Aspekt; Prüfpunkt; Frage; Status; Negative Folgen; Nachweis/Beleg; Notiz). Deployed. ⬜-Befund schließen. (Schärfung für Multi-Org: Standort-Spalte fehlt.)

**Fragen-/Antwort-Design (Träger-Kontext, neu)**
- ⬜ **Fragen ohne Standort-Kontext — für Träger-QMB nicht beantwortbar** [Hansen, R7-4] — QM-Leitung für 5 Dienste kann standortübergreifende Antworten nicht korrekt abbilden. → Optional-Feld „Gilt für welche Standorte?" bei Antwort; mit Multi-Org-Tier: per-Standort-Antworten. [neu]

**Neue Use-Case-Ideen (R7-4)**
- **Träger-/Verbund-Tier:** MVP-Anforderungen im R7-4-Bericht. Marktpotenzial: ~2.200–3.000 Verbundträger DE, ARPU 3–5× Einzeldienst (350–400€/Mt bei 5 Standorten). First-Mover gegenüber orgavision im MD-Readiness-Segment.
- **QMB-Dienstleister-Tier:** Gleiche Infrastruktur wie Träger-Tier (1 Account, N Kunden-Orgs). `traeger_name`-Feld ist Stub — echter Cross-Org-Zugriff fehlt auf DB-Ebene.

---

## Runde 13 (R13) — Phase-4-Verifikation: Sales 2.0 + Usability auf Prod (2026-05-30)
**Kontext:** 4 Personas testen die 12 Phase-4-Features (Issues #213, #227-#237) gegen Prod-Commit f3ddaea. Yildiz (Erst-Login Inhaber, Sprachbarriere) · Sommer (externe QMB, 8 Mandanten, kritischer Power-User) · Müller (Inhaber Single→Multi-Upgrade) · Hansen (Verbund-QMB, 5 Standorte; Wiederkehrer aus R7-4).

**HEART-Querschnitt:** happiness/engagement/adoption/retention/task alle Median 3 · NPS-Median 6.0 (Rückgang vom R11-Peak 7.6 → neue Features bringen neue Reibung) · aesthetics 4 · worth_80€ "teilweise"-Median (1× ja, 3× teilweise).

**P0 — Müssen vor weiterer Sales-Aktivierung fallen**
- ⬜ **MD-Versand: keine Empfänger-Allowlist + keine Two-Step-Confirm** [Hansen, R13-4, `apps/backend/app/api/mappe.py:148-206` + `MappeShareCard.tsx:310-321`, 3/3 Skeptiker bestätigt] — Nur Pydantic-`EmailStr`-Syntax, BG-Versand schluckt Exceptions stumm. Tippfehler in der MD-Adresse → 7 Tage öffentlich abrufbare Patientenmappe via `token_urlsafe(48)`. Art.-9-DSGVO-Risiko (Gesundheitsdaten). → Domain-Allowlist für bekannte MD-/IKK-Domains + Mail-Klick-Bestätigung vor ZIP-Freigabe. **Blocker für Hansens Audit-Termin 15.6.**

**P1 — Trust- und Sales-Hebel**
- ⬜ **KI-Cache teilt Vorschläge org-übergreifend trotz Einrichtungs-Kontext-Prompt** [Sommer, R13-2, `ki_actions_service.py:137-146, 251-262`, 3/3] — `_gap_signature` hasht nur `item_code|answer_signal|pruefteil`, aber `_user_prompt` injiziert staff.count/functions/leistung/pflegesoftware. Erster Org-Aufruf gewinnt den Cache-Key für alle anderen Orgs desselben Prüfteils. Kein PII-Leck (Allowlist), aber stiller Bruch des UI-Versprechens. → Entweder `facts_ctx`-Hash in `_gap_signature` aufnehmen ODER "EINRICHTUNGS-KONTEXT" aus Prompt streichen.
- ⬜ **BatchUpload: UI verspricht ZIP, Backend kann es nicht** [Müller, R13-3, `dokumente/page.tsx:452-454, 799-800` + `BatchUpload.tsx:121` + `documents.py:169-216`, 3/3] — Werbe-Strings sagen „als ZIP/Mehrfach-Auswahl hochladen", `accept` enthält kein `.zip`, Backend iteriert nur `list[UploadFile]` ohne `zipfile`-Entpacken. → Quick-Fix: Strings entschärfen. Mittelfristig: Server-seitiges ZIP-Entpacken.
- ⬜ **Onboarding-Coach: Schritt 4 zeigt Pfeil auf nicht-existentes Element** [Yildiz, R13-1, `OnboardingCoach.tsx:73-79` + `dokumente/page.tsx:509-512`, 3/3] — Coach filtert per `pathname.startsWith("/dokumente")`, aber `MappeShareCard` rendert nur bei `tab==="alle"` UND `role==="inhaber"`; Default-Tab ist `"mappe"`. Tooltip springt zentriert ohne Pointer/Highlight — wirkt kaputt im 90-s-Onboarding. → `showIf` an Tab-State+Rolle koppeln ODER Schritt aus Standard-Flow nehmen.
- ⬜ **Onboarding-Coach auf Mobile defekt** [Yildiz, R13-1, `OnboardingCoach.tsx:56` + `AppSidebar.tsx:267-276`, 3/3] — `querySelector` trifft den ersten Match (Desktop-Link `hidden lg:flex`), `getBoundingClientRect()` liefert `{0,0,0,0}`. Tooltip+Highlight in linker oberer Ecke ohne Klickfläche → 4 von 5 Onboarding-Schritten auf Mobile kaputt. → Sidebar-Selektoren auf Mobile auto-öffnen ODER Hamburger als Target.

**P2 — UX-/Trust-Politur (Bundle für nächsten Sprint)**
- ⬜ **Anti-Halluzinations-Guard nur Längen-Check, keine §-Validierung** [Sommer, R13-2, `ki_actions_service.py:295-312`, 3/3 → Konsens P2] — Defense-in-Depth-Lücke, kein konkreter Schadenfall (Maßnahmen sind als KI-Vorschlag gelabelt).
- ⬜ **Multi-Upgrade ohne Proration-Vorschau** [Müller, R13-3, `BillingSection.tsx:226-249`, 3/3] — Kein `Invoice.create_preview`/`upcoming` vor Klick. Stripe rechnet korrekt nachträglich ab — Trust-Polish, kein Bug.
- ⬜ **„Überspringen" vs. „Nicht mehr zeigen" visuell identisch + unklar** [Yildiz, R13-1, `OnboardingCoach.tsx:228-233, 325-339`, 3/3 → Konsens P2] — Beide grauer Mini-Link, „Überspringen" persistiert nicht. → primärer/sekundärer Stil + Mini-Tooltip „(zeigen wir beim nächsten Login wieder)".
- ⬜ **QM-Vokabular ohne Tooltips, obwohl `GLOSSARY`-Infrastruktur existiert** [Yildiz, R13-1, `dokumente/page.tsx:321` + `apps/web/lib/glossary.ts`, 3/3] — Mappe/Slot/Eigendokument/MD-Mappe/QM-Prüfsiegel/Mappen-Soll-Struktur fehlen im Glossar UND auf /dokumente + Coach. → 5 Einträge + 5 Tooltip-Wrappers (deckt R7/R12-Quick-Win mit ab).
- ⬜ **Tab-Wechsel im BatchUpload verliert ausgewählte Files** [Müller, R13-3, 2/3 → Konsens P2] — Komponente unmountet, `useState<File[]>` weg. `useUnsavedChangesWarning` greift hier nicht (kein Anchor/beforeunload). → State im Parent halten ODER CSS-`hidden` statt unmount.
- ⬜ **/siegel-Verzeichnis ist live aber leer; Opt-In wirbt mit Sichtbarkeit** [Hansen, R13-4, 2/3 → P2] — Cold-Start-UX-Problem (Default `public_seal_optin=false`); Fallback-Text existiert bereits. → Erste-Welle-Outreach an Bestandskunden.
- ⬜ **Audit-Log IP/UA persistiert aber nicht im Inhaber-UI exportierbar** [Hansen, R13-4, `mappe.py:294-308`, 3/3 → P2] — Compliance erfüllt, UX-Gap. → Audit-Detail (IP/UA) aufklappbar + CSV-Export.
- ⬜ **PLZ→Bundesland-Heuristik schluckt Mehrdeutigkeiten** [Hansen, R13-4, `seal_service.py:35-73`, 2/3 → P2] — `"21"`→Hamburg blockt 21339 Lüneburg/Niedersachsen falsch. → 5-stellig oder Disclaimer.
- ⬜ **Progress-Toast hat `estimatedSeconds=30` hartcodiert + aria-live spammt 1Hz** [Hansen, R13-4, `Toast.tsx:39, 89-91`, 3/3] — Kein „dauert länger"-Fallback. → Dynamische Schätzung + 10-s-aria-Throttle.
- ⬜ **Effort-Schätzung (gering/mittel/hoch) ohne Personal-Kalibrierung** [Sommer, R13-2, `ki_actions_service.py:201-202`, 2/3 → P2 unteres Ende] — Scheinpräzision-Risiko.

**Adversarial verworfen (Persona behauptet, Skeptiker widerlegen — wichtig fürs Lernen)**
- 🚫 „Coach + OnboardingCard kämpfen um den Bildschirm (4 CTAs gleichzeitig)" [Yildiz] — Mutual-Exclusive-Design verifiziert: OnboardingCard nur bei `coverage===0 && docs.length===0`, BatchUpload-Auto-Open greift NICHT bei 0% (1-29%), Coach-Backdrop nur ohne Rect.
- 🚫 „Coach verschwindet bei Pfadwechsel ohne Persistenz" [Yildiz] — `useEffect`-Dependency `activeSteps.length` (Z.170) reklammert `stepIndex` bei jedem Pfadwechsel.
- 🚫 „Vorlagen-Vorschau nur Seite 1" [Sommer] — Bewusster Single-Page-Teaser VOR Generierung; volle Multi-Page-Ansicht existiert in `DocPreviewModal` NACH Generierung.
- 🚫 „MEDIFOX-Vendor-Import ohne UI" [Hansen] — Persona hat `StammdatenImportSection` in `konto/page.tsx:685ff` mit Vendor-Dropdown + Preview übersehen. (Wichtige Lehre: nächste Runden müssen `konto/page.tsx` als ganze Seite laden, nicht nur grep'en.)
- 🚫 „Idempotenter Upgrade-Pfad gibt falsches Feedback" [Müller] — Nach `changed:false` lädt `BillingSection.tsx:91-92` `/api/billing/status` neu und blendet Button via `is_multi`-Check aus.

**Positives Querschnitt (4/4 bestätigen)**
- ✅ **PII-Allowlist + Graceful Degradation der KI-Maßnahmen** (`ki_actions_service.py:65-73, 458-466`) — keine Klarnamen im Prompt, sauberer Fallback ohne API-Key. Datenschutz-Argumentation gegenüber GF und Aufsicht damit führbar.
- ✅ **MD-Versand-Mechanik ist 2026er-Hygiene** — 7-Tage-TTL, `secrets.token_urlsafe(48)`, RFC-korrektes 410 Gone bei Revoke, `require_role("inhaber")`, Audit mit IP/UA persistiert. (Nur Empfänger-Verifikation fehlt → P0.)
- ✅ **Self-Serve-Upgrade-Mechanik + Webhook-Idempotenz** — `/api/billing/change-plan` via `Subscription.modify` ersetzt das Single-Abo direkt; `_claim_event` UNIQUE-Constraint + IntegrityError-Race-Schutz.
- ✅ **/siegel-SEO-Hygiene** — canonical pro Filter, JSON-LD ItemList, GET-Form ohne JS, `robots: index`, UWG-konservatives Wording; CSV mit UTF-8-BOM für Excel-Umlaute.
- ✅ **OnboardingCard mit drei klaren Wegen** + `data-coach`-Attribute statt CSS-Selektor-Bingo — refactoring-resistent.

## Runde 15 — Re-Run nach U0–U2+Polish mit Inhaber-Fragenkatalog (5 Personas auf Prod, 2026-06-11)

**Kontext:** Erste Runde NACH dem UI/UX-Umbau (gruppierte Sidebar, Lage-Dashboard, Prüfmodus v0, Rebrand QM-Cockpit). Harness neu: `tools/demo/shot.mjs` (API-Login + storageState → Playwright-Screenshots, VIEWPORT=390x844 für Mobile). NPS-Median 4 — Tiefpunkt seit R8, Ursache: Vertrauensbrüche, nicht Featuremangel.

**Gleicher Tag gefixt (in R16 als Regression VERIFIZIEREN, nicht neu melden):**
- ✅→R16 **Atlas-Crash frische Org** [×5] — FE kennt jetzt `vermutlich-erforderlich`/`anlassbezogen-spaeter` + neutraler Fallback für JEDEN unbekannten Status (`PflichtStatusRead`, StatusAmpel/StatusBadge); KPI-Kacheln+`?filter=` zählen über Status-Familien.
- ✅→R16 **Mappe-Seite hartkodierte 87 %** — echte `GET /api/mappe/coverage` im Ring (0 % bei leerer Mappe ist jetzt die Wahrheit).
- ✅→R16 **Onboarding-Sandwich** — Tutorial-Skip snoozt 7 Tage (localStorage je Org), Coach pausiert während Tutorial; Modal Sie-Form + QM-Cockpit.
- ✅→R16 **Fake-Daten Dashboard** — `/api/me/activity` existiert jetzt (Audit-Log, deutsche Labels, Technik gefiltert), ActivityFeed ohne Mock-Fallback (ehrlicher Empty-State), AutoPilotStrip liest `/api/auto-pilot/jobs`, Mock-Benchmark ausgeblendet bis echte Aggregation (Nicht-bauen-Liste).
- ✅→R16 **Mahn-System MAX(gueltig_bis)** — `weiterbildung_repository.list_due_latest()` (neuester Eintrag je MA+Typ) in Alerts/Lage/Auto-Pilot-Mail + Regressionstests; Auffrischung löscht Alarm.
- ✅→R16 **Digest training_guard** — unioniert Staff-JSON + Tracker-Tabelle; gültiger Nachweis ⇒ nicht überfällig.
- ✅→R16 **/laufend vs. Dashboard** — today_overview + HeuteWaechter um WB-Abläufe + Prüfungstermin erweitert; „alles grün" nur noch wenn wirklich alles grün.
- ✅→R16 **Brand-Sweep** — QM-Cockpit durchgängig (Auth-Panel, Coach, PDF-Kopf/Fuß inkl. base.css, Mail-Betreffe+Absendername, mappe-share/upload-Seiten, Siegel-Embed, Konto-Platzhalter). „QPR-Richtlinie 2026" bleibt (amtlich), Stripe-Produktnamen bleiben (Live-Objekte).
- ✅→R16 **Deutsche Validierungsfehler** — `parseErrorDetail` übersetzt Pydantic-Meldungen + Feldlabels global.
- ✅→R16 **Kauf-Pfad-Widerspruch** — TarifMatrix (mailto, „Keine Zahlung im Tool") von /konto entfernt; UpgradeHint primär → `/konto?tab=abo`.
- ✅→R16 **OG-Bild Siegel** — von `/api/og/seal/[code]` (ging an FastAPI → 404) auf Next-Konvention `/siegel/[code]/opengraph-image` umgezogen.
- ✅→R16 **ASCII-Umlaute neue Widgets** — ERFÜLLT/Klärung/vollständig/gesät/DGUV-Aushänge etc. in HeroScore/HeroPlant/MappeTopBar/AutoPilotStrip.

**Host-Schritte ausstehend (SSH war nicht erreichbar — VOR R16 erledigen):**
- ⬜ nginx: `location /import` + `location /static/ → backend` einspielen (+ /cockpit,/admin,/mappe-share,/upload prüfen — Example aktualisiert in `infra/prod/nginx/qpr-app.conf.example`); bis dahin bleiben Sidebar „Bestand importieren"→Marketing-404 und Branding-Logo-404 LIVE.
- ⬜ Crontab 07:30 `python -m app.services.auto_pilot.scheduler` (infra/prod/README.md).
- ⬜ `.env.prod`: `SMTP_FROM_NAME=QM-Cockpit`.

**Offen aus R15 (P1 — nächste Pakete, Tester dürfen schärfen):**
- ⬜ **1b-Mappe strukturell unvollendbar** [Yıldız R15-4] — 1a-Slots (Pflegeanamnese, Sturz/Dekubitus-Assessments) bleiben Pflicht in 1b-Soll-Struktur, deren Generator-CTA in den eigenen 422-Block läuft. → kuratierte 1b-Slot-Liste (mappe_slots/doc_requirements-Review).
- ⬜ **Mappen-Deckblatt-Renderkollisionen** [„[FEHLQB1", „Hygien0%(einrichtungsb", ×2] — ReportLab-Soll-Struktur-Zeilen: Spaltenbreiten/Truncation.
- ⬜ **Trial-Gate inkonsistent** [×2] — Topbar „Voller Funktionsumfang aktiv" vs. Einzel-PDF-403 „Im Demo nur Online-Vorschau"; Snapshot-ZIP liefert dasselbe PDF. → eine Capability-Matrix als Quelle der Wahrheit.
- ⬜ **Berater-Modell ohne UI/Governance + Multi-Pricing-Arbitrage** [Sommer R15-3] — `POST /api/org/berater` ohne UI/Revoke/Sichtbarkeit; „Multi 199 €" unerklärt → 8 Mandanten als „Standorte" = 199 € statt 640 €; keine „wer-zahlt-was"-Sicht. → Produktentscheidung vor Berater-Outreach (§ 8 Produktplan).
- ⬜ **Zwei Logo-Systeme** [×2] — /cockpit/branding brandet nur UI-Vorschau; PDFs nutzen `org.logo_data_url` (versteckt unter /konto→Organisation). → Konsolidierung = #264.
- ⬜ **Mobile-Pass neue Widgets** [Brenner R15-5] — „Ansehen→" überlappt Titel, Ein-Wort-Spalten, Button auf Text (390px).
- ⬜ **Stripe-Merchant heißt „SSR Medizintechnik UG"** [×2] — Stripe-Dashboard-Einstellung (kein Code); zusätzlich `customer_email` vorbefüllen, Trial-Resttage im Checkout erklären.
- ⬜ **QB2-Antworten trotz `stark`-Signalen „6× entfällt" im Report** [Yıldız R15-4] — Readiness-Mapping prüfen.
- ⬜ **ASA-Pflicht „heute fällig" trotz `profil_unvollstaendig`** [Yıldız R15-4] — Kalender soll bei Profil-Lücke nicht terminieren (K3-Geist).
- ⬜ **Intake-Fragenkatalog mit ue/ae/oe** [Yıldız R15-4] — Katalog-Daten-Sweep (nicht UI).
- ⬜ **34 Pflicht-Titel in Pflege- statt Betreuungssprache (1b)** [Yıldız R15-4] — Atlas-Redaktion in qm-research.
- ⬜ **Maßnahmenplan-PDF nicht abgabefertig** [Sommer R15-3] — UTC-Zeit, snake_case-Slugs, kein Verantwortlich/Frist → gehört zu K1.
- ⬜ **Voice-Memo-Kachel ohne erkennbare Funktion** [Lang R15-2] — entweder Flow sichtbar machen oder Kachel raus.

**Altbefunde in R15 als BEHOBEN verifiziert (aus Offen-Listen streichen):**
- ✅ Stammdaten-Loop (Wizard-Schritt 0 → IK/Adresse auf PDF-Kopf + Deckblatt) [war ×6+×12]
- ✅ 1b-Deckblatt §36/§§114 ff. statt §71 [war ×5]; QB-Labels 1b durchgängig; 1a-Template-422-Sperre
- ✅ Report-Seite 1 gefüllt; Ampel-Erklärung; Assessment-Titel
- ✅ MD-Versand Two-Step (Confirm-Token + Revoke) — R13-P0 adressiert
- ✅ Coach-Dismiss serverseitig persistent; Skip-Link; Mobile-Topbar aufgeräumt

## Runde 16 — Experten-Audits Marketing/Design/UX + Rebrand-Tag (2026-06-11, Prod 98e48f7)

**Kontext:** Drei Experten-Audits (keine Personas) gegen den frisch deployten R15-Stand; parallel beschlossener Site-Rebrand auf QM-Cockpit + Landing-Redesign „Landschaft" (Mockups in qm/audits/mockups/marketing-*.png, Entscheid Lucas). Konsolidierung: runs/2026-06-11-r16-auswertung.md.

**Gleichentags gefixt (in R17 VERIFIZIEREN, nicht neu melden):**
- ✅→R17 **Tutorial-Routing-P0**: Wizard navigiert jetzt zur Flow-Route, Step-Routen werden gefahren, Tour pollt 3 s auf Targets, „completed" nur noch wenn mindestens ein Target gezeigt wurde (sonst Skip + Snooze). Flow-Texte Sie-Form + Umlaute.
- ✅→R17 **CSP/PDF-Vorschau**: frame-src 'self' blob: — Mappe-/Dokument-Vorschau rendert; Plausible nicht mehr geblockt. Mappe-Editor mit Empty-State (Soll-Struktur-Erklärung + Link Slot-Abdeckung), Vorschau-Retry + Neuer-Tab-Fallback.
- ✅→R17 **Mock-Median endgültig**: HeroScore-Bar + AtlasTopBar-Vergleich nur bei echter Quelle (ScoreCompare war schon R15).
- ✅→R17 **Fälligkeits-Chips/Duplikate**: lib/faelligkeit.ts — Kalender-`faellig_am` ist das MAHN-Datum (Fälligkeit − 30/60/90 d je mahn_typ); UI rechnet jetzt echte Fälligkeit + dedupliziert je Pflicht (Konsumenten: /cockpit/pruefung, Dashboard-Heute). WICHTIG für künftige Kalender-Konsumenten: IMMER über diesen Helper.
- ✅→R17 **Redaktions-UI Admin-only** (ADR-0005): Reifegrad-Tabs, Entwurfs-Toggle, FREIGEGEBEN-Badges, Slug-Codes auf Karten nur noch für is_admin; IN-REVIEW-Disclaimer bleibt für alle.
- ✅→R17 **Dev-Sprache Kern-Aktion**: „Status speichern" / „Auf Empfehlung zurücksetzen"; Coach-Schritt 5 ohne Phantom-„Hilfe & Support"-Tab.
- ✅→R17 **Mobile-Overlaps Wurzelfix**: HeuteActions flex-wrap/break-words/CTA-Zeile; HeroPlant-Pill in Kopfzeile.
- ✅→R17 **Marken-Motiv**: HeroPlant = Landschafts-Szene (Hügel/Sonne), Login-Wolken mit Puffs, Landing „Landschaft" mit Ampel-Blüten-Pflanze, Weg-Sektion Säen→Wachsen→Blühen, Preis-Sektion neu (Anker, funktionierender Toggle + Spar-Badge, Multi-Banner, Trust-Zeile).
- ✅→R17 **Site-Rebrand 100 %**: 0 „QPR-2026"-Produktnennungen auf der Marketing-Site (Richtlinien-Keywords bewusst erhalten); Geisterseiten /qm-cockpit /killer-kit /mini-check → 301; FAQ/Schema ohne Phantasie-Features; Datenschutz nennt Plausible wahrheitsgemäß.
- ✅→R17 **ASCII-Sweep systematisch** (Agent über app/+components/, nur sichtbare Strings).

**Offen aus R16 (Tester dürfen schärfen):**
- ⬜ **P0-Rest: AGB/AVV** widersprechen live dem 24-Monats-Verkaufsmodell („30 Tage kündbar", Warteliste/Pilot-Bezug) — NUR durch Anwaltstexte ersetzbar; an Lucas/Daniel eskaliert. Vor Outreach zwingend.
- ⬜ Farbwelten App-Petrol #1A5276 vs. PDF-Teal #1A6B7A + zwei Ampel-Paletten → gemeinsame Token-Quelle [Design D1-1].
- ⬜ Emoji→SVG systemweit (Intent-Modal, QuickActions, Heute, Auto-Pilot, QB-Spalten) [Design D1-2].
- ⬜ Express-Flow: „Leistungs-Settings"+Slugs, „Inferenz starten", >25 s toter Warte-Screen [UX].
- ⬜ /laufend vs. Dashboard-Heute: zwei Aggregations-Quellen → eine [UX, baut auf R15-Fix auf].
- ⬜ Mappen-Deckblatt-Kollisionen (ReportLab) [seit R15].
- ⬜ Katalog-/Datenbestand-Umlaute („Haendehygiene" bis in PDF-Zertifikate) — Backend-/Katalog-Sweep, nicht UI.
- ⬜ Auto-Pilot-Seite: grüner Punkt trotz letzte_ausfuehrung null; ersten Cron-Lauf (07:30) verifizieren.
- ⬜ Wachstums-Szene in Empty-States ausrollen (Readiness Saat / Mappe Blüte) [Design D4-1 Rest].
- ⬜ /static-Logo: nginx-Route ok, Datei fehlt → Branding-Upload-Volume/Persistenz prüfen.
- ⬜ Tutorial-Snooze-Key Fallback `_global` wenn Org-ID beim Mount fehlt (XS).
- ⬜ Stripe-Merchant „SSR Medizintechnik UG" + customer_email vorbefüllen (Stripe-Dashboard/Checkout-Param).
