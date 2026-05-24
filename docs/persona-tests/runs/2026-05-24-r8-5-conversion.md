# Testbericht R8-5 — Squad 7 Emotion/Trust/Conversion
**Persona:** Olaf Brenner, Inhaber ambulanter Pflegedienst (1a), kurz vor Trial-Ende  
**Datum:** 2026-05-24 · **Runde:** 8 · **Level:** 4  
**Org:** Pflegedienst Brenner (org_id 73) · **Assessment:** #59 (token `54997e0c782e45c8a97281ce2e9eb86c`)  
**Trial:** 13 Tage verbleibend · Vollzugang · `is_demo=true` · `avv_accepted=false`

---

## Zusammenfassung

Das Tool zeigt am Trial-Ende einen soliden Grundnutzen: Dashboard ist übersichtlich, Mappe hat per-Slot-CTAs, der Report-PDF S.1 liefert den QB-Überblick. Der zentrale Conversion-Blocker ist die **komplett defekte Geführte Bestandsaufnahme** (`/readiness/{ref}/bestandsaufnahme` → „Unbekannter Fehler" wegen `GET /api/intake/.../catalog` HTTP 500) — das hervorgehobene Haupt-Feature von Runde 8 ist für keinen Testnutzer erreichbar. Daneben fehlen im Abo-Tab ein direkter Buchungs-Link und eine klare Aussage zur Mindestlaufzeit. Das Gap-to-Vorlage-CTA fehlt im Readiness-Wizard (existiert nur in der Mappe). Für Olaf Brenner: der „80 €-Wert"-Moment kommt nie — nicht weil das Produkt schlecht ist, sondern weil die neue Kernfunktion kaputt ist und der Preis zwar steht, aber kein direkter Kaufpfad daneben sitzt.

---

## Befunde

### P0 — Blocker

#### P0-1 [NEU] `GET /api/intake/assessments/{ref}/catalog` → HTTP 500 — Bestandsaufnahme-Seite vollständig defekt [visuell bestätigt]

**Beleg:** Screenshot `_readiness_54997e0c782e45c8a97281ce2e9eb86c_bestandsaufnahme.png` zeigt eine leere Seite mit rotem Alert „Unbekannter Fehler" und einem „Zurück zum Check"-Link — sonst nichts.

Die Route `/readiness/{ref}/bestandsaufnahme` ist deployed (Next.js rendert die Seite), aber der Backend-Aufruf `GET /api/intake/assessments/{ref}/catalog` liefert konsistent HTTP 500 (`Internal Server Error`, `text/plain`). Gleiches gilt für `GET .../plan` (ebenfalls 500). Ursache: Das `intake_seed` wurde auf Prod nicht ausgeführt — die Tabellen `intake_questions`, `intake_options`, `intake_option_actions` existieren (Migration 0017 laut Codebase vorhanden), sind aber leer. `build_catalog()` in `intake_service.py` bricht an einer unbehandelten Exception ab statt einen leeren Katalog zurückzugeben.

**Conversion-Impact:** Die Geführte Bestandsaufnahme ist das beworbene Kernfeature von R8 — im Readiness-Check-Wizard sogar prominent als `✧ Neu`-Badge verlinkt. Ein Trial-Nutzer, der darauf klickt, sieht sofort „Unbekannter Fehler". Vertrauen vernichtet. Das ist der kritischste Befund dieser Runde.

**Fix (zweiteilig):**
1. `seed_intake` auf Prod ausführen (oder via Alembic-Migration die Seed-Daten einbetten).
2. `build_catalog()` defensiv: leeren Katalog zurückgeben wenn `intake_questions` 0 Zeilen hat, statt 500.

---

### P1 — Wichtig

#### P1-1 [NEU] Abo-Tab: Preis sichtbar, aber kein Buchungs-Link + Mindestlaufzeit unklar [visuell bestätigt]

**Beleg:** Screenshot `_konto_tab_abo.png`: Der Tab „Abo & Tarif" zeigt korrekt „80 €/Monat (netto), Mindestlaufzeit 24 Monate" und einen Vergleich Kostenlose Diagnose vs. QPR-2026-Vollzugang. Der CTA „Vollzugang buchen" ist sichtbar — aber führt laut Seiten-Text zu einem Onboarding per „Telefon/E-Mail anfragen" statt einem direkten Checkout-Flow.

**Conversion-Impact:** Olaf Brenner sieht den Preis und klickt „buchen" — landet aber bei einem Kontaktformular-Wunsch (`info@froehlichdienste.de`). Für einen digital-affinen Inhaber, der im Self-Service-Modus ist, ist das ein Kaufabbruch-Trigger. Die 24-Monate-Mindestlaufzeit (= 1.920 € Gesamtbindung) erscheint im Fließtext, nicht als deutlich hervorgehobenes Commitment-Element. Positiv: Preis und Laufzeit sind überhaupt sichtbar (behebt R2-P1-Befund `⬜ Preis nicht im Onboarding`).

**Schärfung:** Schärft offenen Befund aus R6-Osei [×2] „Preis/Laufzeit nicht in App sichtbar" — Preis ist jetzt da, Buchungspfad fehlt aber noch.

**Fix:** CTA „Vollzugang buchen" → direkter Stripe/Payment-Link oder zumindest Mailto mit Pre-filled Subject + Kundennummer. Mindestlaufzeit als Badge oder hervorgehobene Zeile, nicht nur Fließtext.

#### P1-2 [NEU] Gap-to-Vorlage-CTA fehlt im Readiness-Wizard, existiert nur in der Mappe [×1, Code+visuell]

**Beleg:** `GET /api/readiness/assessments/{ref}/gaps` liefert Gap-Objekte ohne `template_id`/`generator_link`-Feld. `TopGapItem` in `dashboard/page.tsx` rendert Gap-Karten als reine Links zurück zum Readiness-Check — kein „Vorlage erzeugen"-Button. In der Mappe (`/dokumente`) hingegen hat jeder leere Slot einen „Entwurf erzeugen"-Button (34 von 42 Slots mit `can_generate=true`).

**Conversion-Impact:** Der entscheidende „Lücke erkannt → Lösung in einem Klick"-Moment (identifiziert als wichtigster 80€-Hebel in der Wissensbasis) existiert in der Mappe, aber nicht dort wo er am meisten wirkt: direkt im Readiness-Wizard bei der C/D-Antwort und auf der Dashboard-Lückenliste. Der Nutzer muss selbst den Weg von der Lücke zur Mappe zur Vorlage finden.

**Fix:** Gap-Objekt um `generator_template_id` erweitern (aus Mappe-Slot-Mapping ableiten); `TopGapItem`-Karte + Readiness-Wizard-Item bei C/D: sekundärer Button „[Vorlage erzeugen →]".

---

### P2 — Sollte

#### P2-1 [NEU] Mappe-Deckblatt: IK-Nummer + Anschrift leer + § 71 Abs. 1 SGB XI für 1a fachlich ungenau [visuell bestätigt, ×6 kumuliert]

**Beleg:** Screenshot `mappe.png` (Seite 1 der PDF): „IK-Nummer: [bitte im Org-Profil eintragen]" und „Anschrift: [bitte im Org-Profil eintragen]" sichtbar. Rechtsgrundlage steht als „§ 71 Abs. 1 SGB XI" — laut R6-Reuter [×3] ist für 1a die korrekte MD-relevante Norm § 114 SGB XI.

**Conversion-Impact:** Das Deckblatt ist der erste Eindruck des Hauptprodukts (Prüfungsmappe). Leere Pflichtfelder und eine falsche §-Angabe lassen das Ergebnis weniger professionell wirken als ein selbst ausgefülltes Word-Dokument — genau das Gegenteil der angestrebten Wert-Kommunikation. Für die Frage „Ist das 80 €/Mt wert?" ist ein leeres Deckblatt ein starkes Nein-Signal.

**Fix:** Onboarding Schritt 1 um Adresse/Telefon/IK erweitern; § 71 → § 114 SGB XI für 1a-Deckblatt.

**Schärfung:** Bestätigt R2/R4/R6-Befund [×6 kumuliert] mit aktuellem Beleg.

#### P2-2 [NEU] Trial-Banner: „schreiben Sie uns einfach an info@froehlichdienste.de" — kein `mailto:`-Link, kein Countdown-Dringlichkeit-Signal [visuell bestätigt]

**Beleg:** Screenshot `_dashboard.png` + `_readiness_....png`: Trial-Banner oben zeigt „noch 13 Tage. Für dauerhaften Zugriff schreiben Sie uns einfach an info@froehlichdienste.de" — die E-Mail-Adresse ist ein anklickbarer Link (gut), aber es fehlt ein Hinweis was nach Trial-Ende passiert (wird gesperrt? Daten weg?). `is_demo=true` + `avv_accepted=false` zeigen: der Account ist noch nicht voll aktiviert.

**Conversion-Impact:** Ohne Klarheit über Post-Trial-Zustand entsteht Abo-Fallen-Angst. Für Olaf Brenner (skeptisch, 80€-Entscheidung) ist Unklarheit = Ablehnung.

**Fix:** Trial-Banner: „Danach bleibt Ihre Diagnose dauerhaft kostenlos — alle anderen Funktionen pausieren" + Button „Vollzugang buchen" direkt im Banner.

#### P2-3 [NEU] AVV-Banner prominent im Konto, aber kein AVV-Akzeptanz-Status in Conversion-Journey [visuell]

**Beleg:** Screenshot `_konto.png`: Gelbe Warnung „Noch ein kurzer Schritt zum Datenschutz: Bevor Sie echte Daten von Pflegebedürftigen hochladen…" — CTA „Jetzt ansehen & bestätigen →" als Inline-Link.

Die AVV muss vor echter Nutzung abgeschlossen sein, aber sie ist nicht Teil der Trial-to-Paid-Conversion-Strecke. Ein Inhaber, der konvertieren will, sollte den AVV spätestens beim Buchen-Klick präsentiert bekommen.

**Fix:** AVV-Bestätigung als Modal/Pflichtschritt vor dem ersten echten Dokument oder im Buchungs-Flow.

#### P2-4 Mappe-TOC `(gültig: – – –)` für alle Entwürfe [visuell, ×2 kumuliert Krüger+eigene Beobachtung]

**Beleg:** Mappe-TOC auf Screenshot `mappe.png` zeigt für den einzigen Eintrag: `[Hygiene / Plan] [ENTWURF] Hygieneplan (gültig: – – –)` — drei separate Null-Felder rendern als Bindestrich-Tripel.

Schärft R4-Krüger-Befund: bei `status=entwurf` entweder `(Entwurf — noch nicht freigegeben)` oder Datumsblock ganz ausblenden.

---

### P3 — Nice to have

#### P3-1 Dashboard First-Run-Welcome fehlt für echte Neukunden [API-Beobachtung]

Das Dashboard zeigt dem frisch registrierten Olaf Brenner sofort „9% — 66 offene Lücken identifiziert". Kein Welcome-Modal/Wizard ist sichtbar (das Feature `a5de5da First-Run-Welcome` ist deployed, aber beim Test nicht ausgelöst worden — möglicherweise wird es nach dem ersten Login-Durchgang dismissed). Die rote Ampel als Erstkontakt ohne Kontext bleibt ein Risiko für Digital-Skeptiker.

#### P3-2 Assessment-Titel `null` → „Assessment: –" im PDF-Header [visuell, ×5+ kumuliert]

Report-PDF Zeile „Assessment: –" sichtbar. Kein Benennungsfeld im Wizard. Schärft R2/R3/R5/R7-Befund — weiterhin unbehoben.

#### P3-3 `score=0.087` + `ampel=rot` bei 9% Bearbeitungsstand ohne Erklär-Kontext [API]

Dashboard zeigt „9% Bearbeitungsstand" und rote Ampel ohne Tooltip, der erklärt dass die Ampel den schlechtesten Befund widerspiegelt, nicht die Gesamtqualität. Schärft R6-Reuter/Osei-Befund [×4].

---

## Fragen-/Antwort-Design (Querschnitt)

**Beobachtung 1 — QB5.3.4: „genügend Zeit" erzwingt Selbstbelastung, fehlt Vorlage-CTA**

Im Legacy-Check: `QB5.3.4 "Steht der verantwortlichen Pflegefachperson genügend Zeit für ihre Aufgaben zur Verfügung?"` mit `bewertungstyp=binaer`. „Genügend" ist normativ undefiniert — Olaf Brenner, der ehrlich mit „nein" antwortet, dokumentiert damit offiziell eigene Unterversorgung. Kein nachgelagerter CTA „Stellenbeschreibung mit Stunden-Regelung erzeugen" ([×4 Tester bestätigen: Nowak, Aydin, Fischer, Reimann]).

Die neue Bestandsaufnahme hätte genau dieses Problem lösen sollen: faktische, neutrale Optionen + inline Template-CTA bei Lücke. Durch den 500-Fehler ist diese Verbesserung unsichtbar.

**Beobachtung 2 — Neue Bestandsaufnahme-Konzeption ist methodisch richtig, aber nicht erreichbar**

Die `intake.ts`-Typdefinitionen zeigen das korrekte Design: `IntakeSignal = "stark" | "teil" | "offen" | "nz"` statt ABCD-Selbstbenotung, `SIGNAL_UI.offen.label = "Wir unterstützen Sie"` statt „Lücke/Defizit", Optionen mit `actions: IntakeAction[]` für inline-CTAs. Das Konzept ist überzeugend und würde die Bereitschaft zu ehrlichen Antworten deutlich erhöhen. Der Mehrwert bleibt aber vollständig verborgen solange der API-Endpunkt 500 zurückgibt.

**Fazit:** Die Bestandsaufnahme-Konzeption ist der stärkste methodische Fortschritt im gesamten Testbetrieb. Ihr vollständiger Ausfall durch fehlende Seed-Daten ist proportional der größte Einzelrückschlag für die Conversion-Story dieser Runde.

---

## Conversion-Journey: Wo entsteht der „80 € wert"-Moment?

| Schritt | Was passiert | Wert-Signal |
|---|---|---|
| Registrierung | Schnell, keine Abo-Falle-Frage im Onboarding (Preis jetzt in Login-Page) | + |
| Dashboard | Begrüßung „Schön, dass Sie da sind, Olaf!" + 9%-Fortschrittsring | + |
| Geführte Bestandsaufnahme (NEU) | „Unbekannter Fehler" — Seite leer | -- (Blocker) |
| Readiness-Check-Wizard | Übersichtlich, QB-Kacheln verständlich, Nachweis-Hinweise hilfreich | + |
| Gap-Liste → Vorlage | Kein direkter CTA in der Lückenliste | - |
| Dokumente/Mappe | Per-Slot „Entwurf erzeugen"-Buttons, 34/42 Slots mit Template | ++ |
| Hygieneplan generiert | PDF in <5s, professionell | ++ |
| Mappe-PDF öffnen | Deckblatt leer (IK/Adresse), § 71 (falsch für MD), TOC mit `– – –` | - |
| Konto/Abo | Preis sichtbar, Buchungs-CTA → nur E-Mail-Anfrage | - |
| **Fazit** | Wert-Momente vorhanden (Generator, Mappe-Slots), aber durch 3 Blockaden (Bestandsaufnahme 500, leeres Deckblatt, kein Checkout) bleibt Trial-Ende-Konversion aus | **nein** |

---

## Visuell bestätigte Befunde

1. **Bestandsaufnahme-Seite defekt** (`_readiness_{ref}_bestandsaufnahme.png`): Roter Alert „Unbekannter Fehler", leere Seite, nur „Zurück zum Check"-Link. Keine Fragen, keine Maßnahmen, kein Stärken-Panel. Direkte Folge: `GET /api/intake/assessments/{ref}/catalog` HTTP 500.

2. **Mappe-Deckblatt leer + falsche §-Angabe** (`mappe.png`): „IK-Nummer: [bitte im Org-Profil eintragen]", „Anschrift: [bitte im Org-Profil eintragen]", „§ 71 Abs. 1 SGB XI" — das erste was Olaf Brenner beim Öffnen der Mappe sieht. Kein vorzeigbares Ergebnis für 80 €/Mt.

3. **Abo-Tab: Preis da, Checkout fehlt** (`_konto_tab_abo.png`): „80 €/Monat (netto), Mindestlaufzeit 24 Monate" lesbar, Feature-Vergleich gut gestaltet, aber CTA führt nur zu E-Mail-Anfrage.

4. **Report-PDF S.1 verbessert** (`report_p1.png`): QB-Ampeltabelle + „Wichtigste offene Punkte" auf Seite 1 sichtbar — R2–R6-P1-Befund (Weißraum) **bestätigt behoben** bei 9% Bearbeitungsstand.

5. **Dokumente/Mappe mit Slot-CTAs** (`_dokumente.png`): Jeder Mappe-Slot hat „Entwurf erzeugen"-Button (34/42 Slots), Slot-Checkliste mit Anforderungen — starkes Conversion-Signal, wenn der Nutzer es findet.

---

## Top-3 Handlungsempfehlungen

1. **Sofort (P0): Intake-Seed auf Prod ausführen + defensive 500-Behandlung** — `seed_intake` ausführen; `build_catalog()` gibt bei leerer DB leeren Katalog zurück statt 500. Bis dahin: `/readiness/{ref}/bestandsaufnahme`-Route verstecken oder mit Fallback-Meldung. Die Bestandsaufnahme ist der einzige echte Conversion-Differenziator gegenüber statischen Vorlagenpaketen.

2. **Kurzfristig (P1): Direkter Buchungs-Pfad im Abo-Tab + Trial-Banner** — „Vollzugang buchen"-Button → Stripe-Link oder Mailto mit Pre-fill, nicht nur Freitext-Anfrage. Trial-Banner: klare Post-Trial-Aussage + Button direkt im Banner. Das ist die letzte Meile zwischen Wert-Erkenntnis und Transaktion.

3. **Kurzfristig (P1/P2): IK/Adresse im Onboarding abfragen + § 114 SGB XI für 1a-Deckblatt** — Ein leeres Deckblatt zerstört den Mappe-Wert-Eindruck. Zwei Felder (Adresse, ggf. IK) im Onboarding-Schritt 1 ergänzen. Parallel § 71 → § 114 für 1a.

---

## Scores

```
happiness:     2  (Guter Start, aber Kernfeature defekt → Frustration)
usability:     3  (Dashboard + Mappe gut; Bestandsaufnahme-Fehler zerstört Flow)
simplicity:    3  (Klare Struktur, aber zu viele offene Lücken auf dem Deckblatt)
aesthetics:    3  (Solides Design, leere Felder + TOC-Artefakte mindern Eindruck)
task_success:  2  (Bestandsaufnahme: 0/1; Vorlage erzeugen: 1/1; Mappe: 1/1; Konto/Tarif: 1/1)
would_recommend: 4/10
worth_80eur:   nein
```

**Begründung worth_80eur=nein:** Die Kernfunktion (Geführte Bestandsaufnahme = objektive Bestandsaufnahme + Maßnahmenplan) ist defekt. Das Deckblatt des Hauptprodukts ist leer. Es gibt keinen direkten Checkout. Für einen Trial-Nutzer am Ende der 14 Tage fehlen alle drei nötigen Elemente: erlebbarer Mehrwert der neuen Funktion, vorzeigbares Ergebnis, einfacher Kaufpfad.
