# QM-Cockpit — UI/UX-Plan

**Stand:** 11.06.2026 · **Basis:** Frontend-Vollinventar (33 App-Routen, 181 Komponenten) + konsolidierte UX-Befunde aus 14 Persona-Runden · **Geltung:** Slice U0 vor dem 1.7., U1/U2 danach · **Ablage:** docs/strategie/

---

## 1. Design-These

**Die UI erzählt noch das alte Produkt.** Sidebar-Brand „QPR-2026", Home ist der Readiness-Check, und das Herzstück des Pivots — das Pflichten-Cockpit mit 335 freigegebenen Pflichten — ist **gar nicht in der Hauptnavigation** (genau wie Mappe-Editor, Auto-Pilot, Delegationen, Branding, Import: Orphan-Routen). Gleichzeitig ist die handwerkliche Basis gut: kanonisches Petrol-Token-System, sauberes UI-Primitive-Set, durchdachte Einzelscreens (Cockpit, Mappe, Dokumente-Tabs).

**Das Redesign ist deshalb kein Facelift, sondern eine Erzähl-Korrektur.** Die neue UI führt entlang der Produkt-These (Produktplan §2):

> **Was gilt für mich? → Was fehlt? → Beleg es. → Bleib prüfungsfähig.**

Vier UX-Prinzipien, abgeleitet aus den Persona-Daten:

1. **Erst Orientierung, dann Tiefe.** Kalte Landung auf roter Ampel mit „66 offene Lücken" ist der dokumentierte Abbruchgrund Nr. 1 in Minute 1 (R2-1/R2-4/R8-5). Jede Erstbegegnung braucht einen geführten nächsten Schritt.
2. **Qualität schlägt Featuremenge.** worth_80€ kippt an Platzhaltern, falschen Labels und 500ern — nicht an fehlenden Modulen (R8-5, R13). Polieren vor Hinzufügen.
3. **Keine Bevormundung, aber auch keine Bevormundungs-Lücke.** Warnungen (AVV, Extern-Nachweise, Quali-Checks) erklären in Alltagssprache, was zu tun ist — statt juristisch zu drohen oder still zu blocken.
4. **Eine Sprache für drei Köpfe.** Inhaberin 60 (12 pt, Glossar, Trust-Signale), mobile PDL (44-px-Targets, 10-Minuten-Sessions), Berater (Export, Mandanten-Wechsel). Default schreibt für die Inhaberin, Tiefe liegt eine Ebene darunter.

**Nicht verhandelbar (Begeisterungs-Inventar, darf das Redesign nicht zerstören):** der <5-Sekunden-Generator-Aha, Mappe-Slots mit Ein-Klick-CTAs, der ABCD-geführte Readiness-Wizard mit Auto-Save, die 1a/1b-Trennung, die Petrol/Inter-„Notion-statt-Behörde"-Anmutung.

---

## 2. Informationsarchitektur: Neue Navigation

### Ist (flache 10er-Liste, Brand „QPR-2026")
Dashboard · Portfolio · Readiness-Check · Dokumente & Mappe · Laufend aktuell halten · Fachgespräch üben · Ereignislog · Fälle & Plausibilität · Mitarbeiter · Konto — **ohne** Pflichten-Cockpit, Mappe-Editor, Chat, Import, Auto-Pilot, Delegationen, Branding.

### Soll (gruppiert, Brand „QM-Cockpit", erzählt den Kreislauf)

```
┌──────────────────────────────┐
│ ◆ QM-Cockpit                 │  ← Rebrand (Entscheidung #8, Sidebar sofort)
│   von Fröhlich Dienste       │
├──────────────────────────────┤
│ ÜBERBLICK                    │
│  ⌂ Start                     │  /dashboard (neues Lage-Dashboard, §4)
│  ⊞ Mandanten                 │  /portfolio (nur bei ≥2 Orgs)
├──────────────────────────────┤
│ PFLICHTEN                    │
│  ☰ Pflichten-Cockpit         │  /cockpit/atlas  ← NEU in Nav (Herzstück!)
│  ⟳ Updates & Fristen         │  /laufend (umbenannt; später Radar)
│  ✎ Auto-Pilot                │  /cockpit/auto-pilot ← entwaist
├──────────────────────────────┤
│ PRÜFUNG                      │
│  ✓ MD-Readiness-Check        │  /readiness (klar als MD-QPR-Modul gerahmt)
│  🗣 Fachgespräch üben         │  /fachgespraech
│  ◔ Prüfungstermin            │  /cockpit/pruefung (Prüfmodus, Q3 — Platz reserviert)
├──────────────────────────────┤
│ DOKUMENTE                    │
│  ▤ Dokumente & Vorlagen      │  /dokumente
│  ▥ Prüfungsmappe             │  /cockpit/mappe ← entwaist
│  ⇪ Bestand importieren       │  /import ← entwaist
├──────────────────────────────┤
│ TEAM                         │
│  ☺ Mitarbeiter & Schulungen  │  /mitarbeiter (inkl. Protokolle, Urkunden, Tracker)
│  ✉ Delegationen              │  /cockpit/delegationen ← entwaist
├──────────────────────────────┤
│ BETRIEB                      │
│  ⚑ Ereignislog               │  /ereignisse
│  ▦ Fälle & Plausibilität     │  /faelle
├──────────────────────────────┤
│  ⚙ Konto & Branding          │  /konto (+ Link-Karte zu /cockpit/branding)
│  💬 QM-Chat                  │  als schwebender Button rechts unten, nicht Nav
└──────────────────────────────┘
```

**Regeln:** max. 3 Einträge pro Gruppe sichtbar lassen, Gruppen-Header non-interactive (12 px, petrol-200, uppercase); aktive Route weiterhin `bg-cta`; Admin-Einträge (R&D, Atlas-Reife) unverändert unten. Mobile: identische Gruppierung im Drawer.

**Auflösung der Doppelstruktur Readiness ↔ Cockpit (IA-Befund #4):** Das Cockpit ist die *dauerhafte* Pflichtenlage, der Readiness-Check das *anlassbezogene* MD-Prüfungs-Modul. Die Gruppen „Pflichten" vs. „Prüfung" machen das räumlich; zusätzlich bekommt der Readiness-Header eine Unterzeile: „Anlassbezogene Selbsteinschätzung für die MD-Qualitätsprüfung — Ihre dauerhafte Pflichtenlage finden Sie im Pflichten-Cockpit."

---

## 3. First-Run & Onboarding (Pain P3/P17/P18)

**Problem:** Nach der Registrierung landet die Nutzerin kalt auf rotem Dashboard; IK/Anschrift werden nie abgefragt (→ Platzhalter auf dem Mappe-Deckblatt); der AVV-Banner schreit Juristendeutsch, bevor irgendein Wert erlebt wurde.

**Soll-Flow (3-Schritte-Geleit statt Coach+Card+Generator gleichzeitig):**

```
┌─ Willkommen bei QM-Cockpit, Pflegedienst Sonne! ────────────────────┐
│ In drei Schritten prüfungsfähig:                                    │
│                                                                     │
│  ① Profil vervollständigen        ② Pflichtenlage ansehen           │
│     Anschrift, IK, 6 Fragen          Was gilt für Ihren Dienst —    │
│     (2 Minuten)                      mit Status-Vorschlägen         │
│     [Jetzt starten]                  (nach Schritt ①)               │
│                                                                     │
│  ③ Erstes Dokument erzeugen                                         │
│     z. B. Ihr Hygieneplan — fertig in unter einer Minute            │
└─────────────────────────────────────────────────────────────────────┘
```

- **Schritt ① erweitert den Onboarding-/Profil-Wizard um Stammdaten-Mini-Block** (Straße, PLZ/Ort, IK-Nummer, Telefon) — vor den 37 Atlas-Feldern, als eigener erster Step. Damit ist das Deckblatt ab Tag 1 vorzeigbar (der StammdatenBanner auf /dokumente bleibt als Fangnetz).
- **Schritt ③ endet bewusst im Generator-Aha** (<5 s zum PDF — der dokumentierte 80-€-Moment).
- **AVV-Banner** wird zum neutralen Info-Hinweis mit Alltagssprache: „Bevor Sie echte Klienten-Daten hochladen: Datenschutz-Vereinbarung (AVV) mit einem Klick abschließen — dauert eine Minute." Mit den jetzt anwaltlich freigegebenen Texten wird daraus ein Ein-Klick-Abschluss statt einer Drohung. Anzeige erst ab dem zweiten Login oder vor dem ersten Upload.
- **Preis-Transparenz:** Tarif + 24-Monats-Laufzeit als ruhige Zeile in Schritt ① („Testphase: voller Umfang. Danach 80 €/Monat — Details im Konto.") — der dokumentierte Abo-Fallen-Verdacht der 50+-Personas verschwindet nur durch frühe Ehrlichkeit.
- **Checkout:** „Vollzugang buchen" führt in den Stripe-Self-Service statt auf mailto (dokumentierter Kaufabbruch R8-5).

---

## 4. Startseite neu: das Lage-Dashboard

**Problem:** Home ist heute der Readiness-Check des alten Produkts. Score (= Fortschritt %) und Ampel (= Qualität) werden vermischt (P9-Verwirrung); die neuen Werte (Pflichten-Cockpit, Mappe-Coverage, Fälligkeiten, Auto-Pilot) sind unsichtbar.

**Soll (eine Seite, vier Fragen):**

```
┌─ Guten Morgen, Frau Köhler ────────────────── [MD-Prüfung: in 20 Tagen ◔] ─┐
│                                                                            │
│ ① WO STEHE ICH?                                                            │
│ ┌────────────────┐ ┌────────────────┐ ┌────────────────┐                   │
│ │ Pflichtenlage  │ │ Prüfungsmappe  │ │ MD-Readiness   │                   │
│ │ ● 132 erfüllt  │ │ ▓▓▓▓▓░░ 34/42  │ │ Ampel B · 91 % │                   │
│ │ ○ 18 offen     │ │ Slots belegt   │ │ bearbeitet     │                   │
│ │ → Cockpit      │ │ → Mappe        │ │ → Check        │                   │
│ └────────────────┘ └────────────────┘ └────────────────┘                   │
│                                                                            │
│ ② WAS IST JETZT DRAN?  (max. 5 Einträge, priorisiert)                      │
│  ▸ Ersthelfer-Nachweis M. Weber läuft in 12 Tagen ab        [Erinnern]     │
│  ▸ Hygieneplan: jährliche Prüfung fällig                     [Öffnen]      │
│  ▸ 3 Dokumente warten auf Freigabe                           [Prüfen]      │
│                                                                            │
│ ③ WAS HAT SICH GETAN?  (Auto-Pilot & Updates, 3 Zeilen)                    │
│  ✓ DGUV-Aushänge aktualisiert (gestern) · ✓ 2 Schulungszertifikate erzeugt │
│                                                                            │
│ ④ [Erste Schritte ▸]  ← nur solange First-Run unvollständig                │
└────────────────────────────────────────────────────────────────────────────┘
```

- Karte 1 trennt die drei Wahrheiten sauber: **Pflichtenlage** (Atlas-Status), **Mappe** (Beleg-Coverage), **Readiness** (MD-Selbsteinschätzung) — mit je einem Satz Erklärung als Tooltip (Score-vs-Ampel-Legende, P9).
- „Was ist jetzt dran" speist sich aus Kalender + Weiterbildungs-Tracker + Dokumenten-Wiedervorlagen — die vorhandenen Daten, erstmals an einem Ort. Das ist zugleich die UI-Heimat für den Q3-Prüfmodus (Countdown-Pill oben rechts → später /cockpit/pruefung).
- Der bestehende Readiness-Block wandert als dritte Karte hinein statt die Seite zu dominieren.

---

## 5. Schlüssel-Flow-Fixes (aus der Pain-Liste, dedupliziert gegen Erledigtes)

**Bereits diese Woche gefixt (nicht erneut einplanen):** §-Referenzen Deckblatt (P4-Teil), Stammdaten-Nudge /dokumente (P17-Fangnetz), Glossar auf /dokumente, PDF-Farbwelt vereinheitlicht, plan.pdf existiert (P20 ist stale — UI-Link prüfen!), Templates-Tab-CTAs/Extern-Hinweise, Cert-/Schulungs-Härtung.

| # | Fix | Befund | Slice |
|---|---|---|---|
| F1 | **1b-Labels dynamisch:** QB-Titel überall live aus dem Katalog (Dashboard-Karten, Mappe-Slots, Report) statt 1a-hartkodiert; 1b-Slot-Struktur korrigieren (QB3 statt QB4/QB5) | P5/P6, R2-3 | U1 (Backend+FE) |
| F2 | **„Trifft nicht zu"-Mechanik:** QB2-auftragsabhängige Items + QB3-AKI/pHKP-Block hinter Eingangsfrage („Bieten Sie … an?"), Bulk-„entfällt", QB4-Freitexte raus aus der Lücken-Zählung | P7/P8/P11 | U1–U2 |
| F3 | **Glossar im Readiness-Wizard:** Fachbegriff-Chips (bestehende detectFachbegriffe-Mechanik) auf Item-Text + Hilfetexte; Begriffe um AKI/pHKP/HKP-RL-Einträge ergänzen | P13 | U1 (klein) |
| F4 | **Assessment-Titel:** Pflichtfeld „Bezeichnung" beim Check-Anlegen (Default „MD-Vorbereitung 2026"), erscheint in Liste + PDF-Header statt „Assessment: –" | P19 | U0 (S) |
| F5 | **Report-Kopf „Fortschr%"-Artefakt** beheben + Wording „Bearbeitungsstand: 13 %" | P1 | U0 (S) |
| F6 | **Mobile-Paket:** Touch-Targets ≥44 px auf Status-Buttons, QB-Deep-Link-Route (404 auf Mobile-Back), Topbar-Badges ins Drawer-Menü | R5, P-Mobile | U1 |
| F7 | **Container-Normalisierung:** Standard `max-w-6xl` für Inhaltsseiten (Ausnahmen: Mappe/Editor full-width, Auth schmal); PageHeader-Pflicht außer bei Eigen-Topbars | Inventar §7 | U1 (mechanisch) |
| F8 | **„Laufend aktuell halten" → „Updates & Fristen"** + Seitenzweck-Einzeiler; Vorbereitung auf Radar Stufe 2 | Wording | U0 (trivial) |
| F9 | **Entwurfs-Wording:** Mappe-TOC „(gültig: – – –)" → „(Entwurf)"; Dateinamen ohne `[ENTWURF]`-Klammer-Spam | Wording | U1 |
| F10 | **Vollfreigabe sichtbar machen:** Reifegrad-Filter-Tabs im Cockpit defaulten auf „Alle (freigegeben)", Review-Disclaimer-Pfade entfallen; stattdessen dezente Zeile „Atlas-Stand 10.06.2026 · 335 Pflichten, juristisch geprüft" — das neue Vertrauenssignal | Vollfreigabe 10.6. | U0 (S) |

---

## 6. Design-System: konsolidieren, nicht neu erfinden

Das Token-System ist gesund (kanonische Petrol-Palette, Ampel-4-Stufen, Inter, 4-px-Raster, 17 Primitives). Beschlüsse:

1. **Keine neue Bibliothek, kein Theme-Wechsel.** Konsolidierung der Eigenbau-Primitives; die petrol-300/400/800-Shims in globals.css werden auf die kanonischen Token zurückgeführt.
2. **Typo-Minima:** Fließtext bleibt `text-sm` (14 px), aber Hinweis-/Hilfetexte nie unter 12 px; Formulare für die 50+-Zielgruppe mit `text-base`-Labels.
3. **Status-Sprache vereinheitlichen:** Ampel (A–D, Qualität) vs. Fortschritt (%, Bearbeitung) vs. Beleg-Status (Mappe) bekommen je ein festes visuelles Muster (Ampel-Dot / Progress-Ring / Slot-Matrix) + eine gemeinsame Legenden-Komponente `<StatusLegende/>`.
4. **Web↔PDF-Kontinuität:** PDFs nutzen seit dieser Woche dieselbe Petrol-Farbwelt (pdf_design_tokens) — das Lage-Dashboard übernimmt umgekehrt die Ampel-Hexwerte der PDFs. Eine Marke, zwei Medien.
5. **Banner-Hierarchie:** max. 1 Banner gleichzeitig über dem Content (Priorität: Verify-Email > AVV > Stammdaten > Trial); weitere wandern als Punkte in „Was ist jetzt dran".

---

## 7. Anti-Scope (bewusst NICHT)

- **Kein Big-Bang-Rebrand vor dem 1.7.** — Sidebar-Name + Gruppen ja (U0), Domain/Marketing-Umzug separat (Entscheidung #8).
- **Kein Komponenten-Framework** (shadcn/MUI/…) — die 17 Primitives reichen; Austausch wäre Wochen ohne Kundennutzen.
- **Kein Dark Mode, keine Theming-Engine** — White-Label erst mit Berater-Pilot (Gate C1).
- **Kein Redesign des Readiness-Wizards** — er ist der bestbewertete Flow; nur F2–F5 chirurgisch.
- **Keine neuen Dashboards pro Rolle** (DSB/QMB-Boards) vor belegter Nachfrage.

---

## 8. Umsetzungs-Slices

| Slice | Wann | Inhalt | Aufwand |
|---|---|---|---|
| **U0 — „Die UI erzählt das neue Produkt"** | vor 1.7. (≈ A10 erweitert) | Sidebar-Gruppen + Rebrand „QM-Cockpit" + alle Orphan-Routen verlinkt; F4 Assessment-Titel; F5 Report-Kopf; F8 Umbenennung; F10 Vollfreigabe-Signal; AVV-Banner-Wording (Texte vom Anwalt einbauen = A4); Checkout-Link statt mailto | 2–3 PT |
| **U1 — „Orientierung & Politur"** | Juli | Lage-Dashboard v1 (4 Blöcke, Daten aus vorhandenen APIs); First-Run-3-Schritte + Stammdaten-Step im Onboarding; Glossar im Readiness (F3); Mobile-Paket (F6); Container-Normalisierung (F7); 1b-Labels dynamisch (F1 Teil 1); F9 | 1,5–2 Wo |
| **U2 — „Tiefe & neue Module"** | Q3, mit B-Roadmap | „Trifft nicht zu"-Mechanik (F2); 1b-Slot-Struktur (F1 Teil 2); Prüfmodus-Route /cockpit/pruefung im neuen Nav-Slot (B4); Radar-UI in „Updates & Fristen" (B8); Editor-2.0-Oberfläche (B6) im Dokumente-Bereich | läuft mit B-Paketen |

**Messpunkte (je Slice, über Persona-Re-Runs R15+):** Zeit bis erstes Dokument < 5 Min; First-Session-Abbruchquote; worth_80€-Quote; „finde ich nicht"-Nennungen für Cockpit/Mappe = 0.

---

## 9. Offene Entscheidungen

1. **Home-Default nach Login:** Lage-Dashboard für alle — oder Readiness-zentriert bleiben, solange der 1.7.-Sprint läuft? (Empfehlung: U0 noch altes Dashboard + Countdown-Pill, U1 schwenkt um.)
2. **„MD-Readiness-Check" vs. „Prüfungs-Check"** als Nav-Label (Empfehlung: MD-Readiness-Check — die Zielgruppe kennt „MD").
3. **QM-Chat als Floating-Button** (Empfehlung) oder Nav-Eintrag behalten?
4. **Wer macht die Persona-Re-Runs R15** nach U0/U1 (gleiche 14-Runden-Methodik, abgespeckt auf 5 Personas)?

---

*Arbeitsgrundlage UI/UX. Änderungen am Slice-Scope über Ergänzung dieses Dokuments. Verwandt: produktplan-umsetzungsphase-2026-06.md (§3, §5), Persona-Runs R1–R14.*
