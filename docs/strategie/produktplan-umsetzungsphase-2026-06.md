# QM-Cockpit — Produktplan Umsetzungsphase

**Stand:** 09.06.2026 · **Status:** Beschlossen (Produktarchitektur), offene Inhaber-Entscheidungen in § 8 · **Ablage:** docs/strategie/ · **Geltung:** bis Ende Q4 2026, Review nach dem 1.7.2026

---

## 1. Wo wir stehen

**Ehrliche Standortbestimmung, alle Zahlen am 09.06.2026 gegen beide Repos verifiziert.**

**Was läuft:** Phase 5 (Epic #280, 39 Sub-Issues) ist code-seitig real abgeschlossen — Atlas-Engine (Loader, N1-Filter, N2-Inferenz, Score, Kalender), Pflichten-Cockpit, Chat mit echtem Tool-Use und Streaming, Mappen-Editor mit Live-PDF und Snapshots, drei Onboarding-Pfade, Dokumentenlenkung mit Versionsketten, Billing. Prod ist seit 7.6. grün, die Deploy-Pipeline gehärtet (Lint-/Test-Gates, Rollback-Anker, Pre-Deploy-Dumps). Die Architektur-Invarianten (org_id aus Session, Atlas read-only, Inferenz = Empfehlung, append-only Audit, Reifegrad-Filter) sind konsequent verankert und getestet. Der Atlas-Snapshot im Produkt ist **aktuell**: VERSION pinnt c376301 (07.06.) mit 335 Pflichten — die Prämisse „Produkt-Pin 221" ist überholt; die Lücke liegt nicht im Sync, sondern in der **Nutzung** der neuen Felder.

**Was klafft — die fünf harten Wahrheiten:**

1. **0 von 335 Pflichten sind freigegeben.** Alle 335 stehen auf `atlas_reife: review` — das gesamte Cockpit läuft 3 Wochen vor dem Stichtag im Disclaimer-Modus. 147 sind gate-reif (`validierung.verdikt: bestanden`, es fehlt nur der menschliche Sign-off via `scripts/freigeben.py`), 188 brauchen Befund-Einarbeitung (Korrekturen liegen oft dokumentiert in `validierung.befunde`, sind aber nicht in die Felder nachgezogen — z. B. ArbSchG-Bußgeld 25k→30k), 27 MD-QPR-Items warten auf externen Rechtsreview (docs/freigabe-queue-extern-mdqpr.md). **Das ist Review-Arbeit, kein Recherche- und kein Code-Problem — und der größte Einzelhebel überhaupt.**
2. **Vorlagen-Lücke:** `mit_vorlage: 1/335`, `qm-research/templates/` existiert nicht, im Produkt-Snapshot liegen 3 echte Atlas-Templates plus Stub (`templates_count: 4`). Die ADR-0006-Infrastruktur hungert; der Templates-Tab zeigt fast überall den Default-Stub.
3. **Inferenz-Lücke im Verkaufskern:** md-qpr 4/82 mit Inferenz-Regeln, Wohngemeinschaft 1/18, die 16 VF-Landesrecht-Pflichten 0 — für ~130 Pflichten kann das Onboarding keinen Status-Vorschlag liefern.
4. **Außenfläche entscheidet über 80 €:** Die Persona-Daten (14 Runden, Peak NPS 7,6) zeigen, dass worth_80€ an Qualität kippt, nicht an Feature-Menge — §-Fehler auf Deckblättern (×6), IK/Adresse-Platzhalter (×12), Font-/Farb-Bruch in der Mappe, AVV/AGB-Platzhalter im Konto. Dazu Frontend-Restanten: Editor-Route ist ein Textarea-Stub (echte Tiptap-Komponente liegt verwaist daneben), Orphan-Routen ohne Einstieg (Branding, Auto-Pilot, Delegationen, Import), Weiterbildungs-Tracker-Job wird vom Scheduler nie dispatcht.
5. **Kein Steuerungsinstrument:** 0 offene Issues, 0 offene PRs. Die ungetrackte Restarbeit (Freigaben, #298-Editor-Verifikation, Lint-Stage-2, qm-tooling-Strategie-Docs auf verwaistem Branch, main 248 Commits hinter Deploy-Trigger) lebt nur in Köpfen und Kommentaren. Das #292/#298-Muster (Features geschlossen, gelöscht, restauriert, nie E2E-verifiziert) darf sich nicht wiederholen.

**Korrigierte Faktenbasis für alle folgenden Beschlüsse** (Schiedssprüche bei widersprüchlichen Kritiker-Angaben): Es sind **335** Pflichten (321 Master + 14 Aliase; das „670" eines Kritikers war ein Zähl-Artefakt). `quelle.stand_datum`/`content_hash` sind **0/335 befüllt** — als Diff-Datenquelle unbrauchbar. `GET /api/intake/assessments/{ref}/plan.pdf` **existiert** seit 25.05. — der „/plan.pdf 404"-Persona-Befund ist stale. Der Auto-Pilot-Scheduler dispatcht **nur** `dguv-aushaenge` und hat keinen Prod-Cron — der Weiterbildungs-Tracker (#275) läuft de facto nie. `sync_atlas.sh` schreibt fälschlich `schema_version: 0.2.0` (real 0.3.0); `Pflicht.cross_refs` im Produktmodell existiert im Atlas-Schema nicht.

---

## 2. Produkt-These

**Ein Satz:** Das QM-Cockpit verwandelt den quellenpflichtigen, versionierten Atlas in den dauerhaft belegten Prüfungszustand eines konkreten Pflegedienstes — Pflicht für Pflicht, Frist für Frist, Dokument für Dokument.

Die fünf Feature-Richtungen sind keine fünf Inseln, sondern ein Kreislauf entlang genau dieser Kette:

```
ATLAS (qm-research, IP)            PRODUKT (QM-Cockpit)
Pflicht ──────────────▶ LOGIKSYSTEM:    Was gilt für mich? Was ist wann fällig? (N1/N2 + Prüfmodus)
   │                                          │
   ├─ Vorlage ────────▶ DOKUMENTE 2.0:   Lücke → Vorlage → gelenktes, lebendes Dokument
   ├─ Nachweis-Mandat ▶ NACHWEISE:       Urkunden/Protokolle, die die Org selbst ausstellen MUSS (QB5)
   │                                          │
   └─ Änderung ───────▶ RADAR/PRÜFMODUS: „Was hat sich geändert, was verfällt, was fragt der MD?"
                                              │
        INDIVIDUALISIERUNG (Querschnitt): alles trägt die Handschrift der Org, nicht des Tools
```

**Roter Faden zur QM-Light-Leitplanke** (docs/strategie/qm-tool-erwaegung.md): Der Wedge „prüfungsfähig werden" verkauft jetzt; die Retention-Frage „warum zwischen Prüfungen zahlen?" beantworten Prüfmodus + Radar + lebende Dokumente + Ablauf-Mahnungen — das sind exakt die QM-Light-Schritte 1–4 (Maßnahmen-Tracking, Fristen-Dashboard, wiederkehrender Re-Check, lebende individualisierte Dokumente). **„Der Generator ist der Hook, die Lenkung ist der Burggraben"** bleibt der strategische Kernsatz: KI-Texte sind kommoditisiert; unkopierbar ist die Kombination aus quellenpflichtigem Atlas, gelenkter Mappe und nachvollziehbarem Rechtsstand.

**Drei Konsolidierungs-Beschlüsse, die alle Module binden** (gegen die von den Kritikern einhellig diagnostizierte Parallelsystem-Bildung):

- **K1 — Ein Maßnahmen-Modell:** Eine neutrale `massnahmen`-Tabelle (Status, Frist, Verantwortlicher, Beleg-Referenz, Kontext-Bezug `bescheid | probelauf | intake | pflicht`) ist das gemeinsame Fundament von Nachprüfungs-Sprint, Probelauf und Intake-Plan. Kein Bescheid-Zwitter (`bescheid_maengel`), kein viertes paralleles Status-System. `pflicht_delegations` bleibt die Mechanik für „MA liefert Nachweis" und wird referenziert, nicht dupliziert.
- **K2 — Eine Frist-Wahrheit:** Die Fälligkeits-Logik (`naechste_pruefung > frequenz > erste_faelligkeit`, `_FREQ_TO_DAYS`) wird aus `calendar_generator.py` in eine gemeinsame pure Funktion extrahiert. Kalender, Prüfmodus, Zertifikats-Gültigkeit und Mahnungen rechnen mit derselben Implementierung. Die drei Mahn-Mechaniken (expiry_reminder 30/14/7, Tracker-Sammelmail 30, Kalender 90/60/30/0) werden auf diese Quelle konsolidiert.
- **K3 — Eine Beleg-Semantik (ADR-pflichtig):** `beleg_status ∈ {gueltig, laeuft_ab}` darf **ausschließlich** aus echten Datumsquellen kommen (`documents.valid_until`, `mitarbeiter_weiterbildungen.gueltig_bis`, künftig `nachweis.gueltigkeit_monate`). Frequenz-Approximation liefert immer `nicht_pruefbar`, nie eine Gültigkeitsaussage. `valid_until` wird **nicht** aus Bescheinigungs-Gültigkeit gesetzt (historische Nachweise dürfen nie auto-„abgelaufen" werden — der MD prüft Vergangenheit). Haftungslinie § 115 SGB XI.

**Anti-These (Nicht-bauen-Liste, wird ins Repo committet):** Kein orgavision-Klon, kein Voll-HTML-Dokument-Fork, kein Schulungs-LMS/Jahres-Unterweisungsplan, kein Mitarbeiter-Self-Service-Portal, keine Fortbildungspunkte-Vergabe, kein Org-„Compliance-Zertifikat" (Siegel bleibt eingefroren), kein Event-Bus/Worker-Framework, keine neue Regelsprache, kein Marktplatz, kein Benchmark vor >100 zahlenden Orgs.

---

## 3. Feature-Module: Beschlüsse

Jedes Modul: Beschluss, MVP-Schnitt, sichtbare Übernahme der Kritiker-Urteile.

### 3.1 Nachweise & Urkunden (vormals „Zertifikate") — **ABGESPECKT BAUEN**, kleine P0-Teilmenge

**Beschluss:** Die QB5-Lücke ist real (26+ Bestellungs-Pflichten mit Schriftform-Mandat, kein Generator), die Out-of-Scope-Disziplin des Konzepts (kein Ersthelfer/Brandschutzhelfer, kein Org-Zertifikat, keine Punkte) wird vollständig übernommen. Vor dem 1.7. nur Härtung des Bestands; der Urkunden-Generator kommt im Juli — **nach** Anwalts-Review.

**Kritik → Konsequenz (übernommen):**
- *Kritik: „Scheduler-Fix in Stunden" ist falsch — kein Prod-Cron, kein Entrypoint, kein Job-Seeding, Default-Filter `dguv-aushaenge`.* → **Konsequenz:** Tracker-Aktivierung wird als ehrliches 1–2-PT-Paket geschnitten: `__main__`-Entrypoint (Muster md_funnel_service), Crontab via cron_wrap.sh, Dispatch-Branch, Job-Seeding pro Org.
- *Kritik: `art=bestellung`-Filter ist als Picker unbrauchbar (4 Duplikat-Paare, Extern-/Nicht-Urkunden-Pflichten, sogar das eigene Out-of-Scope asr-a22 wäre dabei).* → **Konsequenz:** Kuratierte **Allowlist konkreter Pflicht-IDs** (8 Rollen) statt Attribut-Filter; der PflichtDetail-CTA bindet an dieselbe Allowlist. Vorher: Dedup-Renames im Atlas abschließen (§ 4.6), damit persistierte `zertifikate.pflicht_id` nicht danglet.
- *Kritik: vierte unsynchronisierte Rollen-Wahrheit.* → **Konsequenz (entschieden):** Bestellung/Widerruf schreibt `staff_members.functions` und — wo gemappt — den `org_bestehende_rollen`-Fact mit. Das Feature heißt „Funktion bestellen" und muss dann auch die Funktions-Wahrheit pflegen.
- *Kritik: `valid_until` aus Bescheinigungs-Gültigkeit entwertet historische Nachweise.* → **Konsequenz:** K3 gilt; Wiederholung läuft ausschließlich über `org_pflicht_status.naechste_pruefung` + `zertifikate.gueltig_bis`.
- *Kritik: „generischer Praxisnachweis-Slot" existiert nicht.* → **Konsequenz (entschieden):** Neuer Mappen-Slot `qb5.bestellungen_beauftragte` mit bewusster, kommunizierter Coverage-Nenner-Änderung — ohne Slot-Bindung wäre das Kern-Argument („Mappe füllen") hinfällig.
- *Kritik: Reifegrad-Risiko auf rechtsgestaltenden Urkunden; Anwalts-Review „kann nachlaufen" widerspricht eigenem Risiko.* → **Konsequenz:** Keine Atlas-`beschreibung`/`quelle`-Strings als Drucktext (188 mit-auflagen-Items!), sondern kuratierte Rechtsgrundlagen- und Aufgabentexte; **Anwalts-Review vor erster Auslieferung**, nicht vor Marketing.
- *Kritik: ifsg-belehrung-§43 ist eine ID mit zwei Regimen; WEITERBILDUNGS_TYPEN-Enum zu eng.* → **Konsequenz:** Erst-/Folgebelehrung als eigenes Flow-Kriterium; Enum-Erweiterung (`unterweisung-arbeitsschutz`, `gewaltpraevention`) in Stufe 1.
- *Kritik: Stufe 2 „Jahres-Unterweisungsplan mit Soll/Ist" = Schulungs-LMS, explizites Nicht-Ziel.* → **Konsequenz: gestrichen** (Nicht-bauen-Liste).

**MVP-Schnitt:** P0 (vor 1.7., 3–4 PT): Cert-Endpoint härten (Pflichtfelder Referent/Inhalte/Bestätigung, 422 sonst — schließt den Schein-Compliance-Vektor „Ein-Klick → auto-freigegeben"), Extern-Pflicht-Sperre im Tracker (kuratierte ID-Liste + Upload-CTA), Tracker-Aktivierung. P1 (Juli): Bestellungsurkunden-Generator v1 (8 Rollen, Quali-Check-Warnung mit Bestätigungs-Checkbox, PNG-Preview, Verwaltungsliste minimal). Q3: Unterweisungs-Flow (Sammelprotokoll + formular-Variante + Tracker-Upserts); qm-research-PR `nachweis.aussteller`.

### 3.2 Dokumenten-Erstellung 2.0 (Lebende Dokumente) — **ABGESPECKT BAUEN**, strukturell Q3, Mini-P0

**Beschluss:** Richtige Leitplanke (Retention-Kern), ~80 % verifizierter Bestand — aber drei Grundannahmen waren falsch und werden vor Baustart korrigiert. Vor dem 1.7. nur das Pflicht↔Vorlage-Mapping.

**Kritik → Konsequenz (übernommen):**
- *Kritik: Update-Diff-Datenquelle existiert nicht (stand_datum/content_hash 0/335; Loader berechnet keine Template-Hashes — verifiziert).* → **Konsequenz:** Diff v1 läuft über **selbst berechnete Datei-Hashes der Atlas-Templates plus `historie`-Tail**; die Loader-Hash-Berechnung wird als neue Arbeit budgetiert. Kein Backfill-Zwang für 335 Pflichten als Vorbedingung.
- *Kritik: KI/HYBRID-Re-Render bricht das Kernversprechen (generator_context persistiert nur `extra`, Claude wird live neu gerufen).* → **Konsequenz (entschieden):** KI-Output wird beim Erst-Render in `generator_context` persistiert; beim Update-Re-Render werden KI-Sections eingefroren übernommen, Neu-Generierung nur auf expliziten Kunden-Klick. Verhindert zugleich unkontrollierte API-Kosten beim Fanout.
- *Kritik: Slot-Modell hängt per FK an draft_id; Generator-Dokumente haben keine Drafts.* → **Konsequenz:** Datenmodell-Umzug von `draft_id` auf `(org_id, template_key)` **vor** Slice 1 — keine Phantom-Drafts.
- *Kritik: drei kollidierende Slot-Begriffe.* → **Konsequenz (Terminologie festgelegt):** **Mappen-Slot** (Coverage, mappe_slots.py) / **Textbaustein** (org-eigener Absatz, bisher document_template_slots) / **Baustein-Anker** (HTML-Marker im Template). Code, API und Doku werden entsprechend umbenannt.
- *Kritik: Slice 0 verstößt gegen den eigenen Leitsatz (Editor-Verdrahtung stärkt den Wedge nicht).* → **Konsequenz:** Slice 0 = **nur** `atlas_template_map` + `extern/nicht-sinnvoll`-Klassifikation. Editor und Variablen-Katalog nach dem 1.7.
- *Kritik: Agent-Mapping mit 0,5 Tagen Review ist für haftungsrelevante Zuordnungen zu dünn (das eigene Beispiel hygieneplan→§36 war falsch — real § 35 Abs. 1).* → **Konsequenz:** Review mit Quellen-Check pro Paar, ehrlich 1–2 PT.
- *Kritik: Voll-HTML-Fork als „Power-User-Modus" ist die Merge-Hölle durch die Hintertür.* → **Konsequenz: gestrichen.** Es gibt nur den Overlay-Editor (Variablen + Textbausteine auf read-only Standard).
- *Kritik: Disclaimer-Mechanik im Lenkungsblock unspezifiziert.* → **Konsequenz:** Spezifikation vor dem ersten Render mit Quellen-Angabe: Lenkungsblock führt „Basiert auf Vorlage X, Atlas-Stand [Commit-Datum], Reifegrad: in fachlicher Prüfung" als festen, nicht entfernbaren Baustein, solange die Quell-Pflicht nicht `freigegeben` ist; Wording-Freigabe durch Lucas.

**MVP-Schnitt:** P0 (vor 1.7., 2–3 PT inkl. Review): `atlas_template_map.py` — 53 Generator-Templates auf Pflicht-IDs gemappt, Rest klassifiziert als `extern | nicht-sinnvoll | fehlt`; Templates-Tab zeigt echte Vorlagen statt Stub bei ~80–100 Pflichten, „extern"-Pflichten zeigen Upload-CTA statt Stub-Scham. Q3 (in dieser Reihenfolge): #298-E2E-Verifikation → Editor-Verdrahtung (TemplateDraftEditor) → Chips/Anker als echte Tiptap-Nodes → Draft-Seed + Listen-Endpoint → Variablen-Katalog + Server-Resolver (mit **Umstellung** von `_build_context` auf den Resolver — Konsolidierung, kein drittes Kontext-System) → Update-Push v1 (Template-Hash-Diff, „Neue Version aus aktueller Vorlage", niemals Auto-Update). Intake-Texte als Textbausteine: Q4.

### 3.3 Individualisierung — **ABGESPECKT (Q3)**, Mini-P0-Carve-out; Ebenen 3+4 hinter Gates

**Beschluss:** Ebene 1 (Branding) + Server-Variablen-Resolver sind ein sauberer Retention-Baustein **nach** dem Stichtag. Der Pitch wird ehrlich korrigiert; Ebene 3 und 4 werden nicht terminiert, sondern gegated.

**Kritik → Konsequenz (übernommen):**
- *Kritik: „Logo in allen PDFs" verkauft Bestehendes (logo_data_url rendert bereits in alle 53 WeasyPrint-Templates und Zertifikate); wirklich neu sind Farben/Header/Footer — und ausgerechnet das Mappen-Deckblatt (ReportLab) hat KEIN Logo.* → **Konsequenz:** Pitch eingedampft auf „CI-Farben, Briefkopf, Footer + Logo auf dem Mappen-Deckblatt"; **Mappen-Deckblatt-Logo kommt in den MVP** (das sichtbarste MD-Artefakt).
- *Kritik: Slots haben null Produktions-Caller, Marker landen wörtlich im PDF.* → **Konsequenz:** Textbaustein-Render-Wiring ist budgetierte Arbeit in Modul 3.2 (eine Stelle, nicht doppelt); bis dahin keine Slot-Kommunikation im Marketing (R13-Lehre: ehrliche Versprechen).
- *Kritik: CSS-Custom-Properties unter WeasyPrint in @page-Kontexten sind unverifiziertes Risiko.* → **Konsequenz:** Spike vor Umbau; Default-Weg ist direkte Jinja-Interpolation der Farben (Templates laufen ohnehin serverseitig durch Jinja).
- *Kritik: stilles Kontrast-Clamping ist selbst Bevormundung.* → **Konsequenz:** Sichtbare 422-Validierung im BrandingForm (WCAG ≥ 4.5:1), kein stilles Umfärben.
- *Kritik: Cache-Invalidierung fehlt; „Logo-Konsolidierung" zementiert Doppelhaltung.* → **Konsequenz:** Branding-PUT invalidiert mappe_preview_cache/draft_preview/preview_cache; Data-URL wird mit Größenlimit/Recompress aus EINEM Upload-Weg abgeleitet (BrandingForm), Konto-LogoUpload wird deprecated.
- *Kritik: Begleitschreiben vs. Dokumentenlenkung ungeklärt.* → **Konsequenz (entschieden):** Begleitschreiben ist **Korrespondenz, kein QM-Nachweis** — eigener `doc_type=korrespondenz`, kein Mappen-Slot-Zwang, kein Freigabe-Workflow, voller Audit-Eintrag. Es darf der Mappe als Anschreiben beigelegt werden.
- *Kritik: Ebene 3 (eigene Pflichten) unterschätzt Blast-Radius (7 Konsumenten von org_pflicht_status) und ist orgavision-Gravitation; „Juli" ist Vorfestlegung ohne Evidenz.* → **Konsequenz:** Ebene 3 → **Q4 hinter Nachfrage-Gate** (≥5 dokumentierte Kundenanfragen ODER Berater-Pilot verlangt es), Vorbedingung vollständiges Konsumenten-Audit; Brandmauern bestätigt (kein Score-Einfluss, keine Inferenz, Badge „keine rechtliche Prüfung").
- *Kritik: White-Label ohne LOI ist ein Luftschloss.* → **Konsequenz:** bleibt hinter Pilot-LOI-Gate (s. 3.5 Berater-Konsole).

**MVP-Schnitt:** P0 (1–2 PT, „fast geschenkt"): Orphan-Route `/cockpit/branding` aus Konto + Sidebar verlinken; Logo-Konsolidierung. Q3 (1,5–2 Wochen): WeasyPrint-Spike → Farben/Footer auf beiden PDF-Schienen (behebt zugleich den Font-/Farb-Bruch-Befund), Mappen-Deckblatt-Logo, Kontrast-422, Cache-Invalidierung, Begleitschreiben-Template, Variablen-Whitelist 7→~30 Keys via Backend-Katalog.

### 3.4 Logiksystem (Pflichtenlage + Prüfmodus) — **ABGESPECKT BAUEN** — der architektonische Kern von Q3

**Beschluss:** Die Systemfrage ist richtig beantwortet: **kein neues Logiksystem** (N1/N2 + profil-vocabulary SIND das deklarative Regelsystem; der Engpass ist Regel-Inhalt, nicht Ausdrucksstärke). Der Prüfmodus ist die Killer-Anwendung — aber die Headline-Funktion (Diff „seit der letzten Prüfung") ist erst in Q3 lieferbar, und das wird ehrlich so kommuniziert.

**Kritik → Konsequenz (übernommen):**
- *Kritik: /plan.pdf-404-Begründung ist stale (Endpoint existiert seit 25.05., verifiziert).* → **Konsequenz:** **Kein zweites Maßnahmenplan-PDF.** `intake_pdf.build_plan_pdf` wird in Q3 um den Termin-Kontext erweitert — ein Plan, eine Wahrheit.
- *Kritik: org_pflicht_lage als ereignisgetriebener UPSERT-Cache widerspricht der eigenen Analyse (<100 ms/Lauf, keine zwei Wahrheiten) und wäre die dritte Materialisierungs-Schicht.* → **Konsequenz: gestrichen (P2-Reserve).** Zeitachse und Diff laufen über **append-only `lage_snapshots`** (nightly Cron + Snapshot bei Termin-Anlage) + On-Demand-Live-Berechnung. Keine Hooks in PUT /profil, document_lifecycle oder expiry_reminder vor belegtem Performance-Bedarf.
- *Kritik: zweiter Frist-Resolver dupliziert calendar_generator.* → **Konsequenz:** K2 (gemeinsame pure Funktion) ist Vorbedingung der Stufe 1.
- *Kritik: Beleg-Semantik ambivalent (frequenz-Fallback vs. „nie gueltig ohne Datum").* → **Konsequenz:** K3 als ADR, hart.
- *Kritik: Migrations-Inkonsistenz (FK auf noch nicht existierende Tabelle).* → **Konsequenz:** `pruefung_termine` ohne FK (nullable Referenz), zweite Migration in Stufe 1.
- *Kritik: Stufe 0 mit 1–1,5 Wochen frisst ein Drittel des Stichtags-Fensters.* → **Konsequenz:** Radikal gekürzt auf 2–4 PT: Termin-Tabelle + `GET /api/pruefung/lage` als Live-Aggregat (Kalender mit Ziel-Datum, Weiterbildungs-/Dokument-Abläufe) + Dashboard-Countdown-Karte. UI-Route, Snapshots, Chat-Tool: Q3.
- *Kritik: „Status-Report für die Pflegekasse" ist Außenkommunikation mit Rechtsfolgen, kein beiläufiger Ausbau-Punkt.* → **Konsequenz:** eigene Haftungs-/Wording-Entscheidung (§ 8), nicht Teil der Roadmap-Zusage.

**MVP-Schnitt:** P0 (2–4 PT): `pruefung_termine` + Lage-Endpoint + Countdown-Karte. Q3 Stufe 1 (2–3 Wochen): Frist-Extraktion (K2) → `lage_snapshots` + Diff „verfallen/neu/Regression seit Baseline" → Beleg-Dimension (K3) → Prüfmodus-Route `/cockpit/pruefung` mit Sidebar-Eintrag (Orphan-Routen-Lektion) → plan.pdf-Termin-Kontext → Chat-Tool. Stufe 2 (Score v2 mit Beleg-Quote, Bescheid-KI-Parsing): Q4, je eigene Freigabe.

### 3.5 Neue Features (Radar, Nachprüfungs-Sprint, Probelauf, Berater-Konsole) — **DIFFERENZIERT**

**Radar Stufe 1 — P0 (bauen, korrigiert):**
- *Kritik: stand_datum 0/335 — „Felder durchreichen" reicht nicht; rohe Verdikt-Anzeige (188× „mit Auflagen") kann das Vertrauensproblem verstärken.* → **Konsequenz:** Tab „Quelle & Stand" zeigt `quelle.fassung` (Prosa, 335/335 vorhanden), `quelle.abgerufen` und „zuletzt gegen Primärquelle verifiziert am [validierung.datum]". **Das Verdikt selbst wird in v1 nicht kundensichtbar gerendert**; bei freigegebenen Pflichten erscheint stattdessen das Freigabe-Badge. Global: „Atlas-Stand vom [Commit-Datum], 335 Pflichten" im Cockpit. Nebenbei: sync_atlas.sh-0.2.0-Bug und cross_refs-Mismatch fixen.
- Stufe 2 (Q3): kuratierte `radar/aenderungen.yaml` in qm-research (Mensch triagiert Detect-Engine-Issues; lieber 2 korrekte Meldungen/Monat als ein Fehlalarm), `atlas_updates` um `kind/details` erweitert, N1-gefilterte Org-Notifications. **RDG-Wording-Review explizit auch für die org-individuellen Relevanz-Aussagen** („betrifft Ihren Hygieneplan"). Monatlicher Rhythmus inkl. „keine relevanten Änderungen"-Ausgabe. Stufe 3 (Newsletter/Lead-Magnet): Q3 spät — ersetzt den wegfallenden Countdown-Funnel.

**Nachprüfungs-Sprint — P1 (Juli/August), Landingpage sofort:**
- *Kritik: Segment entsteht erst nach den ersten Prüfungen (Bescheide realistisch ab August); 2 von 3 Stichtags-Wochen dafür zu verbrennen ist der Timing-Widerspruch des Konzepts; TAM unvalidiert.* → **Konsequenz:** Vor dem 1.7. nur die Astro-Landingpage `/nachpruefung` als **Validierungs-Gate** (Conversion messen, dann bauen). Bau ab Juli auf dem neutralen Maßnahmen-Modell (K1). KI-QB-Mapping nicht im MVP (manuelle Auswahl aus checklist_items). Setup-Gebühr als **Option**, nie als Gate (Akut-Segment will sofort starten). Vorher/Nachher-Nachweismappe über mappe_snapshots in Stufe 2.

**MD-Probelauf — P1 spät (Q3, nach Sprint):**
- *Kritik: Opus-Vollkosten gegen 80-€-Abo = stilles Margenleck; Maßnahmen-Modell-Abhängigkeit.* → **Konsequenz:** Nur mit Kosten-Mechanik (Session-Kontingent pro Org/Monat, günstigeres Modell für deterministische Phasen — Phasen 1–3+5 sind ohnehin KI-frei). Befunde fließen in K1-Maßnahmen. Disclaimer-Regime von P8 wird auf den Gesamtbericht ausgedehnt: nie Bestehens-Prognose, kein A–D-Score.

**Berater-Konsole — P2 (Q4), hinter drei Gates:**
- *Kritik: 199 € ist laut stripe_plan.py der Flex-Plan (nicht Multi) — Partner-Kalkulation falsch geankert; Berater-legt-Org-an widerspricht dem Zustimmungs-Prinzip aus multi-org-plan.md; AVV-Kette ungeklärt bei Platzhalter-AVV.* → **Konsequenz:** Bau erst nach (a) 2–3 Pilot-LOIs, (b) Inhaber-Entscheidungen (Schreibrechte, wer zahlt, Einladungs-Flow: **Inhaber lädt ein / nimmt an, nie einseitig**), (c) echten AVV-Texten und neu gerechnetem Partner-Pricing. Read-only-Konsole auf org_readiness_summary als erster Schritt.

**Verworfen (aus der 15er-Kandidatenliste, bestätigt):** Mitarbeiter-Portal (Delegation #260 deckt den Kern — stattdessen Sidebar-Link für die Orphan-Route), Benchmark-Echtdaten (Kaltstart), Fortbildungspunkte.

---

## 4. Daten-Hausaufgaben im Atlas (qm-research)

Der Atlas ist das Produkt-IP — und derzeit der Engpass. Konkrete Stückzahlen, priorisiert:

| # | Aufgabe | Stückzahl | Wann | Blockiert sonst |
|---|---|---|---|---|
| 1 | **Freigabe-Kampagne:** 147 gate-reife Pflichten (verdikt=bestanden) via `scripts/freigeben.py` mensch-reviewen und freigeben. Priorität: Tier-A-30 → md-qpr∩bestanden → Rest. Aufwand ~35–40 h Review (147 × ~15 min) | 147 | **Juni, oberste Priorität** | Disclaimer-Modus des gesamten Produkts |
| 2 | **Externer Rechtsreview** der MD-QPR-Queue (docs/freigabe-queue-extern-mdqpr.md) — sofort beauftragen | 27 | Juni (extern, parallel) | Glaubwürdigkeit des Verkaufskerns |
| 3 | **Befund-Einarbeitung** der mit-auflagen-Items (Korrekturen stehen großteils dokumentiert in `validierung.befunde`) | 188 | Q3-Drip, ~10–15/Woche | weitere Freigaben; Drucktext-Tauglichkeit |
| 4 | **Inferenz-Regeln** nachziehen: md-qpr 78 (von 82), Wohngemeinschaft 17, VF-Landesrecht 16 | ~111–130 | Q3, md-qpr-Tier-A zuerst | Onboarding-Status-Vorschläge im Verkaufskern |
| 5 | **`templates/`-Verzeichnis anlegen** (sync_atlas.sh erwartet es) + Drip: 1 parametrisches Bestellungsurkunden-Template (deckt 26 Pflichten), 1 Unterweisungsprotokoll, dann 2–4 Tier-A-Konzepte/Woche; `_meta.yaml` mit `variablen` (CI-validiert gegen profil-vocabulary) und Anker-Deklaration; `build_index.py` leitet `mit_vorlage` automatisch ab | Ziel ~30 bis Ende Sept. | ab Juli | Dokumente 2.0, Vorlagen-Versprechen (heute 1/335) |
| 6 | **Dedup-Rest + ID-Renames abschließen:** 13 offene Duplikat-Cluster (27 geplant − 14 alias_of), 32 Slug-Renames inkl. §-Sonderzeichen-Konvention. **Muss VOR dem Urkunden-Generator passieren** (persistierte pflicht_id-Referenzen) | 13 Cluster / 32 IDs | Juli, vor 3.1-P1 | dangelnde Referenzen, doppelte Cockpit-Einträge |
| 7 | **Schema-Erweiterungen v0.3.x:** `nachweis.aussteller (intern\|extern\|behoerde)`; `nachweis.gueltigkeit_monate` für scharf belegbare Fälle (Ersthelfer 24, Brandschutzhelfer 36, Belehrungen 12, …) | 2 Felder, ~15 Befüllungen | Q3 | Extern-Sperre dauerhaft; Beleg-Dimension K3 |
| 8 | **`radar/aenderungen.yaml`-Konvention** + Kuratierungsprozess aus den Detect-Engine-Issues (Redaktions-Verantwortung: § 8) | laufend, ~2–4 h/Monat | ab Juli | Radar Stufe 2 |
| 9 | **Release-Prozess:** Git-Tag `atlas-2026-Q3`, changelog/-Eintrag, VERSION-Fix (schema_version 0.3.0), cross_refs-Entscheidung (Schema ergänzen oder Produktfeld löschen — Empfehlung: löschen) | 1 Release | Ende Sept. | zitierbarer Kunden-Disclaimer „Atlas-Version 2026-Q3" |
| 10 | **Quellen-Spiegel** (`quellen/` ist leer, lokal_kopie 0/335): mindestens Tier-A + 10 Watchlist-Quellen spiegeln | ~40–50 Dateien | Q3/Q4 | Verfall-Resistenz; Radar-Beleg-Kette bei Link-Rot |
| 11 | `stand_datum`/`content_hash`-Backfill | 335 | **Q4, optional** — Radar v1 braucht es NICHT (Template-Hashes + historie reichen) | maschineller Quellen-Diff (nice-to-have) |

---

## 5. Roadmap

Kalibrierung: 1 Tech-Lead + Agenten; **Lucas' Review ist der Engpass und wird wie ein Budget geführt** (max. 2 parallele Code-Baustellen, Review in Tagesblöcken gebündelt, jede Lieferung mit Einzel-Verifikation — Lehre aus #292/#298). Allererster Schritt: **diese Roadmap als Issue-Backlog ins Repo** (heute: 0 Issues).

### Horizont A — bis 1.7.2026 (3 Wochen): nur was den Wedge schärft

Leitsatz: **Freigeben und polieren schlägt bauen.** Die Persona-Daten sind eindeutig: worth_80€ kippt an §-Fehlern, Platzhaltern und Disclaimern — nicht an fehlenden Features.

| # | Issue-Titel | Abhängigkeiten | Aufwand |
|---|---|---|---|
| A1 | chore: Launch-Backlog als Issues anlegen + Nicht-bauen-Liste committen | — | 0,5 PT |
| A2 | ops: Betriebspaket — MD-Versand-Allowlist-Regression nach Phase-5-Umbau verifizieren (R13-P0), ANTHROPIC_API_KEY auf Prod, `main` aus Deploy-Trigger nehmen, qm-tooling-Doc-Commits (4) cherry-picken | — | 1–2 PT |
| A3 | atlas: Freigabe-Kampagne — 147 gate-reife Pflichten freigeben (Tier-A → md-qpr → Rest); 27er-Queue extern beauftragen | Anwalts-Beauftragung (§ 8.2) | ~35–40 h, läuft über alle 3 Wochen |
| A4 | legal: AVV/AGB/Datenschutz-Platzhalter im Konto durch echte Texte ersetzen | Anwalt | 1 PT Einbau |
| A5 | fix: PDF-Politur-Paket — §-Referenzen Deckblätter, IK/Adresse-Pflege-Nudge, zentrale Farb-/Font-Definition (behebt Helvetica/Navy↔DejaVu/Teal), Glossar-Rollout /dokumente | — | 3–4 PT |
| A6 | feat: Nachweise-P0 — Cert-Endpoint härten (Pflichtfelder, 422), Extern-Pflicht-Sperre, Weiterbildungs-Tracker aktivieren (Entrypoint + Cron + Dispatch + Seeding) | — | 3–4 PT |
| A7 | feat: atlas_template_map — 53 Templates → Pflicht-IDs + extern/nicht-sinnvoll-Klassifikation, Templates-Tab zeigt Realität | Review mit Quellen-Check | 2–3 PT |
| A8 | feat: Prüfmodus v0 light — pruefung_termine, GET /api/pruefung/lage (Live-Aggregat), Dashboard-Countdown | K2 NICHT nötig (v0 nutzt calendar_generator direkt) | 2–4 PT — **Cut-Kandidat** |
| A9 | feat: Radar Stufe 1 — Tab „Quelle & Stand" (fassung + verifiziert-am, ohne Roh-Verdikt), Atlas-Stand global, sync_atlas-0.2.0-Fix, cross_refs-Bereinigung | — | 2–3 PT — **Cut-Kandidat** |
| A10 | marketing: Landingpage /nachpruefung (TAM-Gate) + Sidebar-Rebranding „QM-Cockpit" + Orphan-Links (Delegationen, Import, Branding) | — | 1–2 PT |

Budget-Logik: A3 dominiert Lucas' Kalender (≈1 Woche FTE verteilt); A5–A7 laufen agentenparallel mit gebündeltem Review. A8/A9 fallen zuerst, wenn Freigaben oder Politur länger dauern — **nichts anderes**.

### Horizont B — Q3 2026 (Juli–September)

| # | Issue-Titel | Abhängigkeiten | Wochen |
|---|---|---|---|
| B1 | feat: Neutrales Maßnahmen-Modell (K1) — massnahmen-Tabelle, Kontext-Bezug, Delegations-Referenz, History-Trigger | A1 | 1 |
| B2 | feat: Frist-Extraktion (K2) + Beleg-Semantik-ADR (K3) | — | 0,5 |
| B3 | feat: Nachprüfungs-Sprint MVP — Bescheid-Wizard, Mängel→QB-Mapping (manuell), Maßnahmen auf K1, Countdown, plan.pdf-Termin-Kontext | B1, B2, Landingpage-Signal (A10), RDG-Wording (§ 8.2) | 2 |
| B4 | feat: Prüfmodus Stufe 1 — lage_snapshots + Diff „seit letzter Prüfung", Beleg-Dimension, Route /cockpit/pruefung mit Sidebar-Eintrag, Chat-Tool | B2 | 2–3 |
| B5 | feat: Bestellungsurkunden-Generator v1 (8 Rollen, Allowlist, Quali-Warnung, Slot qb5.bestellungen_beauftragte, Rollen-Sync) | Anwalts-Review Templates, Atlas-Dedup (§ 4.6) | 1–1,5 |
| B6 | feat: Editor 2.0 Kern — #298-E2E-Verifikation, TemplateDraftEditor verdrahten, Chip-/Anker-Nodes, Draft-Seed, Textbaustein-Datenmodell-Umzug, Variablen-Katalog + Server-Resolver (Konsolidierung _build_context) | A7 | 3 |
| B7 | feat: Branding komplett — WeasyPrint-Spike, Farben/Footer beide Schienen, Mappen-Deckblatt-Logo, Kontrast-422, Cache-Invalidierung, Begleitschreiben (doc_type korrespondenz) | A5 (Farb-Zentralisierung) | 1,5–2 |
| B8 | feat: Radar Stufe 2 — radar/aenderungen.yaml-Pipeline, atlas_updates kind/details, N1-gefilterte Notifications, Template-Hash-Diff im Loader | § 4.8, RDG-Review | 1,5 |
| B9 | feat: Unterweisungs-Flow (abgespeckt) — Sammelprotokoll + formular-Variante, Tracker-Upserts, Typ-Enum-Erweiterung, §43-Erst/Folge-Kriterium | B5-Muster | 2 |
| B10 | feat: Dokumente 2.0 Update-Flow — „Neue Version aus aktueller Vorlage", KI-Section-Einfrieren, Lenkungsblock mit Stand/Disclaimer | B6, B8 (Hash-Diff) | 1,5 |
| B11 | feat: MD-Probelauf MVP — Phasen-Orchestrierung (Coverage-Prüferblick, Stichprobe, P8-Preset, Bericht), Session-Kontingent | B1, Kosten-Mechanik | 2 |
| B12 | atlas (laufend): Befund-Drip 188, Inferenz md-qpr, Templates-Drip 2–4/Woche, Q3-Release-Tag | — | parallel, Review-Budget-limitiert |

Sequenz-Logik: B1–B4 zuerst (Kern + heißes Segment), B5–B7 Mitte, B8–B11 hinten. Atlas-Arbeit (B12) hat bei Review-Konflikten **immer Vorrang** vor Feature-Review.

### Horizont C — Q4 2026+

| # | Issue-Titel | Gate |
|---|---|---|
| C1 | feat: Berater-Konsole (read-only zuerst, dann Rolle/Invite/Partner-Billing) | 2–3 Pilot-LOIs + Inhaber-Entscheidungen + echte AVV + neu gerechnetes Pricing |
| C2 | feat: Eigene Pflichten (org:-Namespace) | Nachfrage-Gate + Konsumenten-Audit aller 7 org_pflicht_status-Leser |
| C3 | feat: Score v2 (Beleg-Quote als zweite Achse) + Bescheid-KI-Parsing | B4 stabil; je eigene Freigabe |
| C4 | feat: Pflegekassen-Status-Report (Vorher/Nachher-Mappe als Einreichungs-Artefakt) | **eigene Haftungsentscheidung (§ 8.9)** |
| C5 | feat: Quartals-Re-Check ereignisgesteuert (Radar-Trigger) + Atlas-Quartals-Release kundensichtbar | B8, § 4.9 |
| C6 | feat: §38a-WG-Add-on / Heimaufsicht-Crosswalk | Atlas-16-Länder-Tiefe (qm-research-Backlog) |
| C7 | feat: Custom-Variablen, per-Dokument-Branding, Intake-Texte als Textbausteine | B6/B7 |
| C8 | perf: org_pflicht_lage-Materialisierung | nur bei belegtem Performance-Bedarf |
| C9 | feat: Echter Branchen-Benchmark (ersetzt Mock #262) | >100 zahlende Orgs |

---

## 6. Pricing- & Packaging-Implikation

Die dokumentierte Spannung (80-€-Anker vs. ADR-0001-Ziel 150–250 € vs. Persona „bei 50 € sofort") wird **über Tiers aufgelöst, nicht über den Einheitspreis** — die WTP-Daten stützen Mehrpreis nur im Akut-Segment und bei Multi-Org:

**Kern (80 €/Monat, unverändert):** Readiness, Mappe, Generator, Pflichten-Cockpit, Kalender/Mahnungen, Nachweise & Urkunden (3.1), Prüfmodus-Basis (Termin/Countdown/Lage), Radar-Anzeige (Stufe 1+2), Branding-Basis (Logo + Farben). Begründung: Nachweise haben das schwächste eigenständige Kaufsignal (als Paywall konvertieren sie nichts, als QB5-Füller stützen sie das Kernversprechen); Ablauf-Mahnungen und Radar sind **Retention-Mechanik — Retention paywallt man nicht**.

**Akut-Paket (Nachprüfungs-Sprint):** Sprint-Funktionalität im Abo enthalten (Conversion-Brücke ins 24-Monats-Abo); optionaler geführter Start (Bescheid-Erfassung als Call) einmalig ~249–490 € — **Option, nie Gate**. Referenzpreis-Argumentation gegen Berater-Tagessatz (750–1.250 €) läuft übers Marketing, nicht über Produkt-Schranken. Preisfestlegung: § 8.1.

**Pro-/QM-Light-Tier (Q4, Ziel ~129–149 €):** Lebende Dokumente komplett (Update-Flow mit Diff, Textbausteine im Editor), Radar mit Dokument-Folgewirkung, Quartals-Re-Check, MD-Probelauf-Kontingent, erweiterte Individualisierung. Das ist der Pfad, der die ADR-0001-Preisambition trägt — aber erst, wenn die Politur-Basics sitzen (Personas: Qualität kippt die Schwelle, nicht Features).

**Multi/Partner:** Träger-Bündel 199 € besteht. Partner-Tier (Richtwert 45–60 €/Mandant) erst nach Pilot-LOIs und **Neuberechnung** (Kritiker-Befund: 199 € ist laut stripe_plan.py der Flex-Plan, nicht das Multi-Bündel — Kalkulationsbasis prüfen). §38a-Add-on (+15–25 €) erst mit Atlas-Tiefe (C6).

---

## 7. Risiken-Register

| # | Risiko | Schwere | Gegenmaßnahme |
|---|---|---|---|
| R1 | **Haftung/UWG:** rechtsgestaltende Urkunden, Prüf-Aussagen, Radar-Relevanz-Hinweise (RDG-Nähe), Siegel-Optik | Hoch | Ein gebündeltes **Anwalts-Paket** (§ 8.2): Urkunden-Templates, Sprint-Claims, Radar-Einordnungen, AVV/AGB, Siegel-Wording. Konservative Wording-Linie: „Bescheinigung/Urkunde/Hinweis", nie „Zertifizierung/garantiert/prüfungssicher". Keine Bestehens-Prognosen, kein A–D-Score im Probelauf. K3-ADR als Haftungslinie § 115 SGB XI. |
| R2 | **Disclaimer-Modus:** 0/335 freigegeben — Produkt verkauft Substanz, die juristisch ungeprüft markiert ist; 188 mit-auflagen-Items enthalten dokumentierte unkorrigierte Fehler | Hoch | Freigabe-Kampagne als oberste Juni-Priorität (A3); bis dahin keine Atlas-Texte als Drucktext in Urkunden/Lenkungsblöcken; Review-Disclaimer fest im Lenkungsblock verankert. |
| R3 | **Ein-Personen-Review-Engpass** (Hauptursache von #292/#298, 6 roten Deploys, Batch-Closings) | Hoch | WIP-Limit max. 2 Code-Baustellen; Issue-Backlog mit Einzel-Verifikation (A1); Atlas-Review schlägt Feature-Review; externer Jurist entlastet die 27er-Queue; Cut-Kandidaten in Horizont A vorab benannt. |
| R4 | **Schein-Compliance:** Ein-Klick-Nachweise ohne Substanz, Urkunden ohne Qualifikation, eigene Pflichten im Score | Hoch | A6-Härtung (Pflichtfelder + Selbsterklärung im Audit); Quali-Check-Warnung mit Bestätigungspflicht; eigene Pflichten nie im Score (C2-Brandmauer); generierte Dokumente starten als `entwurf`. |
| R5 | **Daten-Lücken tragen Features nicht** (Vorlagen 1/335, Inferenz md-qpr 4/82, dokumente_links dünn) | Mittel-Hoch | § 4-Plan mit Stückzahlen; Features explizit an Datenstand gekoppelt (B5 wartet auf Dedup, B8 auf radar/-Konvention); ehrliches `nicht_pruefbar`-Wording statt Rot-Inflation. |
| R6 | **Radar-Fehlalarm oder Funkstille** kehrt das Vertrauensargument um; Kuratierung ist Dauerlast (~2–4 h/Monat) | Mittel | Kuratierte YAML statt Auto-Publish der Hash-Diffs; monatlicher Rhythmus inkl. „keine Änderungen"; Redaktions-Verantwortung explizit zuweisen (§ 8.7); Quellen-Spiegel aufbauen (§ 4.10). |
| R7 | **Deploy-/Prozess-Risiko:** main 248 Commits zurück als aktiver Trigger; Doku-Drift (CLAUDE.md: 221 Pflichten, Next 14) | Mittel | A2 (Trigger entschärfen, Branch-Hygiene); CLAUDE.md/Doku-Sync als Teil von A1. |
| R8 | **KI-Stückkosten** (Opus im Probelauf/Chat) fressen Marge des 80-€-Abos | Mittel | Session-Kontingente, Modell-Mix (deterministische Phasen KI-frei), Prompt-Caching (existiert); Kosten-Monitoring vor B11-Launch. |
| R9 | **Timing-Falle Nachprüfungs-Segment:** zu früh gebaut (Bescheide erst ab ~August), zu spät vermarktet | Mittel | Landingpage als Mess-Gate ab sofort (A10), Bau ab Juli; SEA-Budget-Entscheidung an Conversion koppeln. |
| R10 | **Editor-Altlast:** #298-Wiederherstellung nie E2E-verifiziert | Mittel | Verifikations-Issue als harter erster Schritt von B6 — vor jedem Ausbau. |

---

## 8. Offene Entscheidungen (nur Lucas/Daniel)

> **Entscheidungs-Log 09.06.2026 (Inhaber-Entscheid):**
> - **Zu 1 — ENTSCHIEDEN:** Pricing bleibt **80 € Standard** (single) und **199 € Multi-Mandant** (Träger-Bündel; entspricht dem bestehenden `billing_service`-Stand: single 80 €/24 Mon., multi 199 €/24 Mon., flex 199 € monatlich kündbar). Akut-Setup-Call-Preis und Pro-Tier-Zielpreis Q4 bleiben offen.
> - **Zu 2 — ERLEDIGT:** Anwalts-Review ist abgeschlossen, Ergebnis: alles in Ordnung. Konsequenz: Freigabe-Blocker für A3/A4/B3/B5 entfallen; Atlas-Sammelfreigabe wird umgesetzt (alle 335 Pflichten, inkl. der 27er-MD-QPR-Queue).
> - **Zu 4 — ENTSCHIEDEN:** Berater-Pilot wird angestoßen. Outreach-Paket: [berater-pilot-paket.md](berater-pilot-paket.md). Grundsatz: Berater default lesend, delegierbar je Mandant; Einladung nur durch Inhaber.
> - Offen bleiben: 5 (Radar-Redaktion), 6 (Sprint-Vermarktung), 7 (eigene Pflichten), 8 (Rebranding-Zeitpunkt), 9 (Pflegekassen-Report), 10 (24-Monats-Laufzeit Akut) sowie die Restpunkte aus 1.

1. ~~**Pricing-Architektur bestätigen**~~ → entschieden, siehe Log: 80 € Standard / 199 € Multi-Mandant; Akut-/Pro-Tier-Preise weiterhin offen.
2. ~~**Anwalts-Paket beauftragen**~~ → erledigt 06/2026, Review bestanden.
3. **Priorisierungs-Mandat Horizont A:** Daniel trägt mit, dass im Juni fast nichts Neues sichtbar wird — die Kapazität geht in Freigaben, Politur und Rechtstexte. A8/A9 sind die einzigen sichtbaren Mini-Features und fallen zuerst.
4. ~~**Berater-Kanal**~~ → entschieden: Pilot läuft an, siehe [berater-pilot-paket.md](berater-pilot-paket.md).
5. **Radar-Redaktion:** Wer kuratiert monatlich die Änderungs-Meldungen (2–4 h/Monat Dauerlast) — Lucas, Daniel, externer Fachautor?
6. **Nachprüfungs-Sprint-Vermarktung:** SEA-/Landingpage-Budget und Conversion-Schwelle, ab der gebaut wird; wer führt die geführte Bescheid-Erfassung in der Pilotphase durch?
7. **Eigene Pflichten (Individualisierung Ebene 3):** Nachfrage-Gate-Kriterium festlegen (Vorschlag: ≥5 dokumentierte Kundenanfragen oder Berater-Pilot-Anforderung) — oder ganz verwerfen.
8. **Rebranding #281:** Zeitpunkt und Umfang des Umzugs „QPR-2026" → „QM-Cockpit" (Sidebar sofort in A10; Domain/Marketing wann?).
9. **Pflegekassen-Status-Report (C4):** Einreichungs-Artefakt mit Außenwirkung — bauen ja/nein (Haftungsentscheidung, nicht Roadmap-Automatismus).
10. **24-Monats-Mindestlaufzeit** im Akut-Kontext: Bleibt sie Pflicht, oder bekommt das Akut-Segment eine kürzere Brücke (z. B. 6 Monate + Übergang)? Persona-Daten deuten auf Friktion beim reaktiven Segment.

---

*Beschlossen als Arbeitsgrundlage. Änderungen an Modulscope nur über Ergänzung dieses Dokuments + Issue-Referenz. Die Nicht-bauen-Liste (§ 2) gilt, bis sie hier explizit revidiert wird.*