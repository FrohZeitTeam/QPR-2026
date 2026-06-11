# Runde 15 (R15) — Persona-Re-Run nach U0–U2 + Polish: „Sieht es nach Handarbeit aus?"
**Datum:** 2026-06-11 · **Prod-Stand:** 275a5f4 (U0/U1/U2 + Polish live, Atlas 79263d5 mit 321 freigegeben) · **Personas:** 5 (Köhler/Lang/Sommer/Yıldız/Brenner) · je eigene Wegwerf-Org auf Prod, Screenshots via tools/demo/shot.mjs
**Fokus:** Fragenkatalog des Inhabers („ergibt alles Sinn, funktioniert alles, sieht es gut aus, hilft mir das Feature wirklich, wirkt es überladen, kann ich individualisieren, sinnige Abrechnungsanzeige für Multi-Accounts, E-Mail vs. Download …") quer über First-Run, Power-Flows, Multi-Mandant, 1b und Kauf-Entscheidung.

## HEART-Querschnitt
| Persona | happiness | usability | simplicity | aesthetics | task_success | NPS | worth_80€ |
|---|---|---|---|---|---|---|---|
| Köhler (Inhaberin 58, 1a, First-Run) | 2 | 2 | 2 | 3 | 3 | 3 | nein (heute) |
| Lang (QMB Power-User, 1a 45 MA) | 2 | 2 | 3 | 3 | 2 | 4 | nein → ja nach Fixes |
| Sommer (Beraterin, 8 Mandanten) | 2 | 3 | 3 | 3 | 3 | 4 | teilweise · **199€-Multi: nein** |
| Yıldız (1b Betreuungsdienst) | 2 | 3 | 3 | 2 | 3 | 4 | nein → ja nach P0+P1 |
| Brenner (Trial-Käufer unter Druck) | 2 | 2 | 2 | 3 | 2 | 3 | **nein — kauft diese Woche nicht** |
| **Median** | **2** | **2** | **3** | **3** | **3** | **4** | **nein** |

R13-Median war 3/3/3/4/3 · NPS 6 · „teilweise" — **R15 fällt ab.** Nicht weil das Produkt schlechter wurde (die Wertschöpfungskette Wizard→Inferenz→PDF wird von allen 5 gelobt), sondern weil zwei neue P0 (Atlas-Crash, Fake-/Falsch-Zahlen) das Vertrauen in ALLE Anzeigen zerstören. O-Ton Köhler: „das Produkt lügt an zu vielen Stellen."

## Kernbild in einem Satz
Die neue Oberfläche (Sidebar-Gruppen, Lage-Dashboard, Prüfmodus) wird verstanden und als aufgeräumt empfunden — aber die **Kern-Seite crasht für jede frische Org**, drei Dashboard-Widgets **erfinden Daten**, zwei Ampel-Flächen **widersprechen sich**, und genau daran kippt worth_80€ bei 4 von 5 Personas.

## Befunde konsolidiert (mit Fix-Status dieses Commits)

### P0
| # | Befund | Quelle | Status |
|---|---|---|---|
| 1 | **/cockpit/atlas crasht deterministisch für jede frische Org** — Inferenz liefert `anlassbezogen-spaeter` (29×)/`vermutlich-erforderlich` (10×), `STATUS_AMPEL`/`PflichtStatus` (AtlasPflichtCard.tsx:60, useAtlasPflichten.ts:21) kennen die Werte nicht, kein Fallback → `TypeError: reading 'label'` → Error-Boundary. Kaskade: Pflicht-Detail, Templates-Tab, QuelleBox, Delegation unereichbar. Kernfeature des Pivots für Neukunden tot. | **alle 5** [×5] | **GEFIXT** — `PflichtStatusRead`-Typ + beide Vorschlags-Werte gemappt + neutraler Fallback in StatusAmpel/StatusBadge (nie wieder Crash bei unbekannten Werten); KPI-Kacheln + ?filter= zählen über Status-Familien |
| 2 | **/cockpit/mappe zeigt hartkodierte „87 % vollständig — 5 von 6 Punkten erfüllt"** bei real 0 % (page.tsx:169 `progress={0.87}`) — Fake-KPI in Prod, widerspricht Dashboard-Coverage | Yıldız, Köhler [×2] | **GEFIXT** — echter `GET /api/mappe/coverage` verdrahtet (Ring, Slots, Auto-Refresh bei mappe:reorder) |
| 3 | **Onboarding-Sandwich**: Tutorial-Modal („Was bringt Dich heute zu QPR-2026?") + OnboardingCoach gleichzeitig auf jeder Route; „Später erinnern" persistiert nichts → Modal bei jedem Load; Du/Sie-Mix; alte Marke | Köhler, Lang, Brenner [×3] | **GEFIXT** — Skip snoozt 7 Tage (localStorage je Org), Coach pausiert solange Tutorial aktiv ist, Modal jetzt Sie-Form + „QM-Cockpit", Karten-Subtexte ohne Routen-Slugs |
| 4 | **Branding-Logo-Upload kaputt auf Prod**: POST 200, aber `/static/branding/<org>/logo.png` → 404 — nginx routet `/static` zur Marketing-Site (gleiches Muster: `/import` → Marketing-404 [×2], OG-Bild `/api/og/...` ging an FastAPI = nie erreichbar) | Brenner, Köhler, R15-1 | **TEILGEFIXT** — OG-Bild auf Next-Konvention `/siegel/<code>/opengraph-image` umgezogen (kein nginx-Fix nötig); nginx-Example um `/import`, `/cockpit`, `/admin`, `/mappe-share`, `/upload`, `/static/` ergänzt. **Host-nginx-Reload steht aus (SSH down)** |

### P1 (Vertrauen & Konsistenz)
| # | Befund | Quelle | Status |
|---|---|---|---|
| 5 | **Dashboard erfindet Daten**: ActivityFeed zeigt 5 hartkodierte Fake-Events („Delegation erstellt gestern 16:42" bei 1h alter Org; `/api/me/activity` existierte im Backend gar nicht), AutoPilotStrip komplett statisch (widerspricht echter Auto-Pilot-Seite), Branchen-Median `quelle:"mock"` | Köhler, Lang, Sommer, Brenner [×4] | **GEFIXT** — neuer Endpoint `GET /api/me/activity` (Audit-Log, org-scoped, deutsche Labels, Technik-Actions gefiltert) + Feed ehrlich (Empty-State statt Mock); AutoPilotStrip liest `GET /api/auto-pilot/jobs` (pausiert/fällig-seit/nächster Lauf); Mock-Benchmark ausgeblendet bis echte Aggregation existiert (Nicht-bauen-Liste) |
| 6 | **Mahn-System ignoriert Auffrischungen**: kein MAX(gueltig_bis) je (MA, Typ) — dokumentierte Hygiene-Auffrischung lässt „27 Tage abgelaufen"-Alarm auf Dashboard//cockpit/pruefung/Sammelmail bestehen → „Ich lerne in Woche 1, die Mahnungen zu ignorieren" | Lang | **GEFIXT** — gemeinsames `weiterbildung_repository.list_due_latest()` (neuester Eintrag je MA+Typ) in Alerts-API, Prüfmodus-Lage und Auto-Pilot-Mail + Regressionstests |
| 7 | **Wochen-Digest (training_guard) liest Tracker-Tabelle nicht** — Mail „Brandschutz überfällig" vs. UI „noch 512 Tage gültig"; zwei parallele Datenhaltungen | Lang | **GEFIXT** — Digest unioniert Staff-JSON + `mitarbeiter_weiterbildungen`; gültiger Nachweis ⇒ nicht überfällig |
| 8 | **/laufend „Heute ist alles grün" während Dashboard 5 offene Punkte zeigt** — today_overview las nur Dokument-Fristen + Maßnahmen | Lang, Köhler [×2] | **GEFIXT** — today_overview + UI um WB-Abläufe (neuester je MA+Typ) + Prüfungstermin-Fenster erweitert; Grün-Text präzisiert |
| 9 | **Kauf-Pfad-Widerspruch**: oben Stripe-Self-Checkout (live, funktioniert), unten TarifMatrix mit mailto + „Keine Zahlung im Tool"; UpgradeHint-mailto an gesperrten Features | Brenner, Sommer [×2] | **GEFIXT** — TarifMatrix von /konto entfernt (BillingSection deckt Tarif ab); UpgradeHint primär → `/konto?tab=abo`, mailto nur noch sekundär. **Offen: Stripe-Merchant „SSR Medizintechnik UG"** (Stripe-Dashboard-Einstellung, kein Code) |
| 10 | **Rebranding halbfertig**: Sidebar „QM-Cockpit", aber Login-Panel/Coach/alle PDF-Fußzeilen/Mails/Share-Seiten/Siegel-Embed „QPR-2026" | Smoke + alle 5 | **GEFIXT** — durchgängiger Brand-Sweep Web+Backend (~30 Stellen; PDFs, Mail-Betreffe, Absendername, base.css-Fußzeile, öffentliche Token-Seiten). Bewusst NICHT: „QPR-Richtlinie 2026" (amtlich), Stripe-Produktnamen (Live-Objekte), Marketing-Site/Domain (offene Inhaber-Entscheidung) |
| 11 | **1b strukturell unvollständig machbar**: 1a-Slots (Pflegeanamnese, Sturz/Dekubitus) bleiben Pflicht in der 1b-Soll-Struktur, deren Generator-CTA in den eigenen 422-Block läuft | Yıldız | **OFFEN** — braucht kuratierte 1b-Slot-Liste (mappe_slots/doc_requirements-Review), nicht heißfixbar |
| 12 | **Mappen-Deckblatt-Renderkollisionen** („[FEHLQB1", „Hygien0%(einrichtungsb") in Soll-Struktur-Zeilen | Yıldız, Sommer [×2] | **OFFEN** — ReportLab-Zeilenlayout (Spaltenbreiten/Truncation) gezielt nacharbeiten |
| 13 | **Trial-Gate inkonsistent**: Topbar „Voller Funktionsumfang aktiv" vs. Einzel-PDF-Download 403 „Im Demo nur Online-Vorschau"; Snapshot-ZIP liefert dasselbe PDF | Brenner, Köhler [×2] | **OFFEN** — Capability-Matrix Trial vereinheitlichen (entweder Download frei ODER ZIP gaten + Banner ehrlich) |
| 14 | **Berater-Modell ohne UI/Governance**: `POST /api/org/berater` ohne UI, kein Revoke, Berater unsichtbar in Mitgliederliste; „Multi 199 €" unerklärt → Arbitrage (8 Mandanten als „Standorte") ; keine „wer zahlt was"-Sicht im Portfolio | Sommer | **OFFEN** — Produktentscheidung (Berater-Pilot-Paket!), nicht heißfixbar; gehört in die Pilot-Konditionen |
| 15 | **Zwei Logo-Systeme**: /cockpit/branding brandet nur UI-Vorschau, PDFs nutzen org.logo_data_url unter /konto→Organisation | Brenner, Sommer [×2] | **OFFEN** — Konsolidierung = Branding-Paket (#264); kurzfristig entschärft der nginx-/static-Fix den 404 |
| 16 | **Mobile-Layout neue Widgets**: „Ansehen→" überlappt Titel, Ein-Wort-Spalten, Button auf Text | Brenner | **OFFEN** — gezielter Mobile-Pass über Lage-Dashboard/Listen (44px-Targets existieren, Grid-Umbrüche fehlen) |

### P2 (Auswahl)
- ASCII-Umlaute in neuen Widgets („ERFUELLT", „Klaerung", „vollstaendig", „gesaet", „DGUV-Aushaenge") [×3] — **GEFIXT** in HeroScore/HeroPlant/MappeTopBar/AutoPilotStrip/Confirm-Dialogen; **Intake-Fragenkatalog (ue/ae/oe) bleibt OFFEN** (Katalog-Daten, eigener Sweep).
- Login-Fehler roh englisch („value is not a valid email address") — **GEFIXT** global in parseErrorDetail (deutsche Übersetzungen + Feldlabels).
- QB2-Antworten landen trotz `stark`-Signalen als „6× entfällt" im Report (Yıldız) — **OFFEN** (Readiness-Mapping prüfen).
- ASA-Pflicht „heute fällig" für 11-MA-Betrieb trotz `profil_unvollstaendig` (Yıldız) — **OFFEN** (Kalender soll bei Profil-Lücke nicht terminieren).
- 34 Pflicht-Titel in Pflege- statt Betreuungssprache für 1b (Yıldız) — **OFFEN** (Atlas-Redaktion, qm-research).
- Maßnahmenplan-PDF nicht abgabefertig: UTC-Zeit, snake_case-Slugs, kein Verantwortlich/Frist (Sommer) — **OFFEN** (gehört zu K1 Maßnahmen-Modell).
- Stiller Dokument-Overwrite weiter live [×8 kumuliert] — **OFFEN** (bekannter Befund, Editor-2.0-Paket #298).

## Positiv verifiziert (alte Befunde, jetzt bestätigt behoben — Wissensbasis aktualisieren)
- Stammdaten-Loop geschlossen: Wizard-Schritt 0 fragt IK/Adresse nach, PDF-Kopf + Mappen-Deckblatt tragen sie korrekt (alter ×6-Befund) [Köhler, Brenner, Yıldız]
- 1b-Kernkorrektheit: Deckblatt § 36 + §§ 114 ff. (statt § 71), QB-Labels durchgängig 1b, 1a-Templates 422-geblockt, Report-Seite 1 voll [Yıldız]
- Inferenz wirkt nachvollziehbar (14 MA → ASA verschwindet, 306→283) [Köhler]
- Ein-Schritt-Schulungsflow (Protokoll + Zertifikate + Tracker in einem POST) wird als „das Beste am Produkt"-Kandidat gelobt [Lang]
- Bestellungsurkunden: 8 kuratierte Rollen, saubere PDFs, Rollen-Sync [Lang]
- MD-Versand mit Confirm-Token + Revoke (R13-P0 adressiert) [Sommer]
- Abo-Seite transparent (80 €/24 Mo./Trial klar), Stripe-Checkout funktioniert bis zur Zahlseite [Brenner, Sommer]
- Auto-Pilot-Mail real verschickt + idempotent; DGUV-422-Schutz konsistent [Lang]

## Fragenkatalog-Antworten (konsolidiert)
- **Ergibt alles Sinn / verstehe ich, warum ich das tue?** Wizard, Lage-Dashboard-Karten und Prüfmodus: ja. Nicht verstanden: „Multi-Zugang 199 €" (wofür genau?), Delegationen vs. Auto-Pilot-Abgrenzung (Lang: „beides ‚automatisch'?"), Branding-Seite (wirkt mächtig, brandet aber nur die UI-Vorschau).
- **Funktioniert alles?** Nein — Atlas-Crash (P0/gefixt), /import-404, Logo-404, OG tot. Die API-Schicht darunter war durchweg 200.
- **Ist es komisch in der Handhabung?** Onboarding-Sandwich (gefixt), Welcome-Modal-Wiederkehr (gefixt), Beraterin braucht 3 Logins → OrgSwitcher existiert, aber Einladung nur per API.
- **Sieht es gut aus / nach Handarbeit?** Desktop ja (Petrol-Linie, Lage-Dashboard gelobt) — Mobile teils nein (Überlappungen), und ASCII-Umlaute + Fake-Widgets wirkten „nach KI-Demo" (Kernkritik; größtenteils gefixt).
- **Hilft mir dieses Feature wirklich / braucht es diese Anzeige?** Countdown, Heute-Block, Coverage: ja. Verzichtbar bzw. schädlich: Mock-Benchmark (entfernt), statischer Auto-Pilot-Strip (jetzt echt), Voice-Memo-Kachel ohne Funktion dahinter.
- **Fehlt hier eine Anzeige?** Beraterin: konsolidierte „wer zahlt was"-Übersicht im Portfolio (offen, Produktentscheidung). QMB: „seit letzter Prüfung geändert"-Diff (Prüfmodus-Snapshots, geplant Q3). Käufer: Trial-Resttage beim Checkout (Stripe zieht sofort — offen).
- **Wirkt es überladen?** Dashboard grenzwertig (7 Blöcke) — durch Wegfall von Mock-Benchmark + ehrlichem Activity-Feed entschärft; /konto-Tab „Abo" hatte doppelte Tarif-Darstellung (TarifMatrix entfernt).
- **„Ich denke, ich könnte hier draufklicken"** — Sidebar „Bestand importieren" (404, nginx offen), Coach-Karten-Subtext „/dokumente Atlas-Templates" sah aus wie Link (gefixt), Billing-Buttons im Berater-Kontext enden im 403 (offen).
- **Sinnige Abrechnungsanzeige für Multi-Accounts?** Heute: je Org einzeln unter /konto, im Portfolio nichts. Multi-Plan deckt rechtlich „Standorte" ab, wird aber als Berater-Schlupfloch lesbar → Partner-Pricing-Entscheidung nötig (§ 8 Produktplan, Empfehlung unten).
- **E-Mail sinnvoll oder Download-Button?** Mappe: beides existiert (ZIP + MD-Versand mit Confirm) ✓. Gewünscht: Maßnahmenplan als „an Mandanten/Team senden" (offen), Prüfungstermin-Erinnerung als Mail (offen, Scheduler-Cron!). Tracker-Mails: jetzt konsistent mit UI (gefixt).
- **Kann ich individualisieren, wie ich es mir wünsche?** Logo auf Dokumenten: ja (org.logo_data_url, von Brenner end-to-end bewiesen) — aber versteckt und vom Branding-Tab entkoppelt (offen #264); Berater-Briefkopf: nein (offen, Pilot-Anforderung).

## Empfehlungen
1. **Deploy dieses Fix-Pakets + Host-Schritte:** nginx-Locations (/import, /static) einspielen, Crontab 07:30 Scheduler, SMTP_FROM_NAME=QM-Cockpit — alles dokumentiert, wartet nur auf SSH-Erreichbarkeit. Danach Re-Smoke (Atlas-Seite frische Org, /import, Logo-URL).
2. **Stripe-Konto-Hygiene (kein Code):** Merchant-Anzeigename „SSR Medizintechnik UG" → Fröhlich Dienste/QM-Cockpit; Checkout-E-Mail vorbefüllen (`customer_email`); Trial-Resttage-Hinweis im Checkout-Text.
3. **1b-Slot-Kuration** (Befund 11) als nächstes fachliches Paket — bis dahin erreicht kein 1b-Dienst 100 % Mappe; gleiches Ticket wie Deckblatt-Rendering (12).
4. **Trial-Capability-Matrix vereinheitlichen** (13) — eine Quelle der Wahrheit für „was darf Trial", Banner-Text daraus generieren.
5. **Berater-/Multi-Pricing entscheiden** (14, § 8 Produktplan) — vor Berater-Outreach: Partner-Tarif oder explizite Multi-Definition („verbundene Standorte eines Trägers"), Portfolio-Billing-Übersicht, Berater-Einladung im UI.
6. **R16 als kurzer Verifikations-Run** nach Deploy: nur P0-Regression (Atlas frische Org, Mappe-Ring, Onboarding einmalig, /import, Aktivität echt) + Mobile-Pass-Stichprobe.
