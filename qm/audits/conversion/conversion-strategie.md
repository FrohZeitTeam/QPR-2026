# Conversion-Strategie QPR-2026

> Owner: Teammate „strategie" (Team qpr-conversion). Stand 2026-05-25.
> Aufbauend auf: bestehende Segment-Landing (`apps/marketing/src/components/Segmente.astro`,
> Commit 2534f53), #76 „Free-Tier raus, nur 80 €+Trial" (b15e530), Untapped-Segmente
> (`docs/persona-tests/untapped/`), Conversion-Befunde Runde 8 (`runs/2026-05-24-r8-5-conversion.md`),
> HEART-Verlauf (`docs/persona-tests/_metrics.md`).
> Test-/Funnel-Events stimmen mit Teammate „ux" ab; Segment-USP-Kernsätze mit „usp".

---

## 0. Ausgangslage (das Conversion-Problem in einem Satz)

Bei **50 €** würden die meisten sofort kaufen, bei **80 €** zögern sie. Die HEART-Daten zeigen:
`worth_80€` schwankt zwischen 0 % und 40 % über 8 Runden — **kein einziger Trial-Nutzer am
Trial-Ende (R8) sagte „ja, 80 € wert"**. Die Lücke ist **nicht der Preis an sich**, sondern:

1. **Wert-Beweis kommt zu spät / nie an** — der „80 €-Moment" (Lücke erkannt → Dokument auf
   Knopfdruck) wird durch Blocker verdeckt (R8: Bestandsaufnahme HTTP 500, leeres Mappe-Deckblatt).
2. **Risiko liegt voll beim Käufer** — 24-Monate-Bindung (= 1.920 € Commitment), Buchung nur per
   E-Mail an `info@froehlichdienste.de` statt Self-Service, unklarer Post-Trial-Zustand.
3. **Eine Botschaft für alle** — der akute Nachprüfungs-Fall (hohe Zahlungsbereitschaft) und der
   Berater (Mengen-Hebel) bekommen dieselbe Präventiv-Botschaft wie der zögernde Einzeldienst.

Diese Strategie adressiert alle drei: **Segment-Differenzierung** (Wert je nach Schmerz beweisen),
**Risiko-Umkehr** (Käuferrisiko senken), **Lead-Magnet** (Wert vor dem Login zeigen),
**Objection-Handling** (Zögern direkt kontern), **Test-/Messplan** (Hypothesen statt Bauchgefühl).

**Leitprinzip:** Den Preis nicht senken — den **wahrgenommenen Wert über den Preis heben** und das
**Risiko senken**, bis 80 € günstig erscheinen.

---

## 1. Segment-spezifische Landing-Botschaften

Bestehende Landing adressiert 3 Segmente generisch (`Segmente.astro`: Einzeldienst / Träger /
Berater) — alle mit demselben Präventiv-Frame „in wenigen Stunden prüfungsfähig". Das verschenkt
die beiden Segmente mit der **höchsten Zahlungsbereitschaft** (Wiederholungsprüfung, Berater).
Empfehlung: **vier Segment-Landingpages** (`/fuer/einzeldienst`, `/fuer/nachpruefung`,
`/fuer/traeger`, `/fuer/berater`), gespeist aus einem gemeinsamen Hero-Component mit `segment`-Prop.
Die `Segmente.astro`-Kacheln verlinken dorthin (heute sind sie tote Erklärtexte).

> USP-Kernsätze je Segment von Teammate „usp" (`qm/audits/conversion/usp-wettbewerb.md`); je Segment
> unten als **USP (usp)** zitiert. Gemeinsamer Kern über alle Segmente: **Plausibilität statt
> Vollständigkeit — „wir finden die Lücken vor dem Prüfer"**; das Differenzierungs-Versprechen dreht
> sich pro Segment auf die jeweils größte Angst/JTBD.
>
> **Cross-cutting Messaging-Guardrail (von usp, bindend):** Die KI-Konzept-Vorlagen sind aktuell ein
> **P0-Blocker auf Prod**. Bei **keinem** Segment „erstellt fertige Dokumente" versprechen — immer
> **„findet die Lücken + liefert die Vorlage"**. Gilt für alle Hero-/Sub-/CTA-Texte unten.

### 1.1 Einzeldienst (präventiv, zögernd) — der heutige Default

- **Schmerz:** „Die Prüfung kommt, ich weiß nicht, ob ich bestehe — und 80 €/Mt für etwas, das ich
  vielleicht nicht brauche, ist mir nicht egal."
- **USP (usp):** „Sie sehen in 15 Minuten, wo Sie vor der neuen MD-Prüfung wirklich stehen — mit echter
  1a/1b-Trennung und Spezialvorlagen für AKI und pHKP, die kein Vorlagenpaket hat."
  *(Differenzierung: Spezialisierung + Tiefe statt Gemischtwaren-QM.)*
- **Hero:** „Am Prüftag wissen, dass alles grün ist." *(heutiger Hero ist gut — beibehalten)*
- **Sub-Botschaft-Verschiebung:** Wert **vor** Preis. Statt „in wenigen Stunden prüfungsfähig" →
  „**Sehen Sie in 15 Minuten, wo Sie stehen — ohne Login, ohne Risiko.**" + usps Tiefe-Beleg
  (1a/1b-Trennung, AKI/pHKP) als zweite Zeile. Preis erst nach erlebtem Wert.
- **Risiko-Anker auf der Seite:** „14 Tage testen + Geld-zurück-Versprechen" (s. §2) direkt unter dem CTA.

### 1.2 Wiederholungsprüfung / Nachprüfung (akut, höchste WTP) — NEU, Priorität 1

Das Segment mit der höchsten und preisunelastischsten Zahlungsbereitschaft
(`untapped/wiederholungspruefung.md`): Existenzangst (Vergütungskürzung, § 74-Kündigung,
öffentliche Veröffentlichung), harte Frist (6–12 Wochen), schmerzgetriebener Sofortkauf.
Referenzgröße ist **nicht 80 €/Mt**, sondern der drohende Vergütungsverlust / der Berater-Tagessatz
(750–1.250 €). Hier zieht der „bei 50 € sofort"-Effekt **nicht** — Preis ist zweitrangig.

- **USP (usp):** „Sie haben einen Maßnahmenbescheid und eine Frist — QPR-2026 übersetzt den Bescheid in
  konkrete Schritte und zeigt schwarz auf weiß, dass die Lücken vor der Nachprüfung geschlossen sind."
  *(Differenzierung: einziger Anbieter mit akutem Vorher/Nachher-Beleg; höchste WTP laut Untapped #1.)*
- **Hero:** „**Maßnahmenbescheid bekommen? Schließen Sie genau die beanstandeten Punkte — fristgerecht
  und belegbar.**"
- **Sub:** „Sie haben C/D kassiert und eine Frist auf dem Tisch. QPR-2026 übersetzt Ihren Bescheid in
  konkrete Schritte, zeigt nur die Punkte, die Sie schließen müssen, liefert je Punkt die passende
  Vorlage und bündelt eine Vorher/Nachher-Mappe für den Wiederholungsbesuch."
  *(Wording „liefert Vorlage", nicht „generiert fertige Nachweise" — Guardrail.)*
- **Urgency-Hebel:** Frist-Countdown statt Stichtag-Countdown (das Datum kommt aus dem Bescheid des Nutzers).
- **CTA:** „Bescheid hochladen → Schließ-Liste in 15 Min" (zugleich der stärkste Lead-Magnet, s. §3.1).
- **Pricing-Hinweis (statt 80 €/Mt-Frame):** „Bruchteil einer externen Beraterstunde — und sofort verfügbar."

### 1.3 Träger & Verbünde (Mengen) — NEU geframt

- **Schmerz:** Mehrere Standorte, heute kein Sammel-Dashboard, kein Org-Switch (Single-Org-Limit,
  `untapped/qm-berater-reseller.md`). Insellösungen, uneinheitlicher Stand.
- **USP (usp):** „Sehen Sie für alle Standorte auf einen Blick, welcher Dienst prüfungsbereit ist und
  welcher nicht — bevor der MD bei einem davon klingelt." *(Differenzierung: Sammel-/Portfolio-Sicht
  über Plausibilität, nicht pro Einzeldienst.)*
- **Hero:** „**Alle Standorte auf einem Stand — bevor der MD bei einem davon klingelt.**"
  *(Vision-Frame; „ein Login, ein Blick" bewusst NICHT als Live-Behauptung, s. Realismus-Flag.)*
- **Sub:** „Wir bauen die Portfolio-Sicht: je Standort die Ampel, einheitliche Mappen. Als Pilotpartner
  gestalten Sie mit." *(„kommt"-Framing, kein Live-Versprechen.)*
- **CTA + Risiko-Umkehr:** „Verbund-Pilot anfragen" + Mengenkondition statt 24-Mt-Einzelbindung.
- **Realismus-Flag (von usp bestätigt):** Sammel-Dashboard/Multi-Org ist **noch nicht gebaut** (Aufwand
  L, LOI-gated). Landing nur mit **Pilot-/LOI-CTA** live nehmen, als Vision/„kommt" framen — **nicht** als
  fertiges Feature behaupten → sonst Vertrauensschaden bei Demo.

### 1.4 Berater & Agenturen (Kanal-Hebel) — NEU geframt

- **Schmerz:** Will viele Mandanten gleichzeitig prüfungsfit machen; Tagessatz ist die Kapazitätsgrenze;
  heute 10 Logins, kein Überblick (`untapped/qm-berater-reseller.md`).
- **USP (usp):** „Betreuen Sie mehr Mandanten in gleicher Zeit — QPR-2026 macht die Lückenanalyse, die
  Sie sonst pro Dienst von Hand machen, und Sie bringen die Beratungstiefe." *(Differenzierung: Werkzeug,
  das den Berater skaliert, nicht ersetzt — wir sind Kanalpartner, nicht Konkurrenz.)*
- **Hero:** „**Mehr Mandanten in gleicher Zeit prüfungssicher — QPR-2026 macht die Lückenanalyse, Sie
  bringen die Beratungstiefe.**"
- **Sub:** „Standardisierter Prüf-Workflow über Ihr Portfolio, abgabefertige Artefakte mit Ihrem
  Briefkopf. Das mandantenübergreifende Sammel-Dashboard kommt — als Partner gestalten Sie es mit."
  *(Sammel-Dashboard als „kommt", nicht live.)*
- **Risiko-Umkehr:** Partner-Tier mit **flexibler Laufzeit** (projektbezogene Beratung ≠ 24-Mt-Bindung)
  + Mengen-/Affiliate-Modell.
- **Realismus-Flag (von usp bestätigt):** Multi-Mandanten-Kern ebenfalls L / noch nicht gebaut →
  **Affiliate/Workaround** (separate E-Mail je Mandant, dokumentiert) als Brücke vor 1.7.2026; Partner-Tier
  als „kommt" framen, nicht behaupten.

**Priorisierung der Segment-Landings (Wirkung × Aufwand):**

| Segment | Wirkung | Aufwand (Landing) | Feature fertig? | Priorität |
|---|---|---|---|---|
| Wiederholungsprüfung | sehr hoch (WTP, Sofortkauf) | S (Copy + Frist-Countdown) | ~80 % vorhanden, Nachprüf-Modus = S–M | **1** |
| Einzeldienst (Reframe) | hoch (Gros des Traffics) | S (Copy + Lead-Magnet-Einbau) | ja | **2** |
| Berater | hoch (Mengen-Hebel) | S (Copy) | Kern L, Affiliate-Brücke S | **3** (Lead-Capture jetzt, Feature folgt) |
| Träger | mittel-hoch | S (Copy) | Kern L | **4** (LOI-Capture jetzt) |

---

## 2. Risiko-Umkehr (konkret)

Das größte Käuferrisiko ist nicht der Monatspreis, sondern **1.920 € Gesamtbindung über 24 Monate**
plus ein **friktionsbehafteter, nicht-Self-Service-Kaufpfad** (R8-P1-1). Drei Hebel, nach Wirkung × Aufwand:

| # | Hebel | Was konkret | Wirkung | Aufwand | Priorität |
|---|---|---|---|---|---|
| R-A | **Self-Service-Buchung statt E-Mail** | „Vollzugang buchen" → Stripe-Checkout (oder mind. Mailto mit Pre-fill + Kundennr.) direkt im Abo-Tab und im Trial-Banner. Heute: nur `info@froehlichdienste.de`-Anfrage → Kaufabbruch (R8-P1-1). | sehr hoch | S–M | **1** |
| R-B | **Geld-zurück-Versprechen** | „30 Tage Geld zurück, wenn QPR-2026 Sie nicht prüfungsfähiger macht — ohne Begründung." Senkt die gefühlte 1.920 €-Wette auf „faktisch risikofrei". Auf Landing + Preis-Seite + Checkout. | hoch | S (Policy + Copy) | **2** |
| R-C | **Laufzeit entschärfen** | Option A: kürzere Laufzeit (12 Mt) als Standard, 24 Mt nur mit Rabatt. Option B: Laufzeit-Wording umdrehen — „kalkulierbar über zwei Prüfzyklen" als Vorteil framen statt Bindung. Berater/Nachprüfung brauchen ohnehin **flexible/kurze** Terms. | hoch | S (Wording) – M (echte 12-Mt-Option) | **3** |
| R-D | **Post-Trial-Klarheit** | Trial-Banner: „Danach bleibt Ihre Diagnose dauerhaft kostenlos — alle anderen Funktionen pausieren, nichts wird gelöscht." Beseitigt Abo-Fallen-Angst (R8-P2-2). | mittel | S | **2** |
| R-E | **Daten-Souveränität** | „Jederzeit exportieren, Konto löschen, Daten in 30 Tagen weg." Steht schon in FAQ — **prominenter** auf Checkout/Landing ziehen. | mittel | S | **3** |

**Reihenfolge:** R-A zuerst (ohne Kaufpfad ist jede andere Optimierung wirkungslos), parallel R-B + R-D
(reine Copy/Policy, sofort wirksam), dann R-C.

**Wichtig (Ehrlichkeit):** R-A setzt voraus, dass der R8-P0-1-Blocker (Bestandsaufnahme HTTP 500)
behoben ist — sonst leitet ein guter Kaufpfad auf ein kaputtes Kernfeature. Reihenfolge:
**erst P0-Blocker fixen, dann Kaufpfad öffnen.**

---

## 3. Lead-Magnet (Wert vor dem Login)

Heute muss der Nutzer sich registrieren, bevor er irgendeinen Wert sieht — und stößt dann auf Blocker.
Zwei Lead-Magneten, die den **Wert-Beweis vor das Commitment** ziehen:

### 3.1 Schatten-Prüfung / Bescheid-Schnellcheck (No-Login) — Priorität 1

**Für Wiederholungsprüfung (akut):** „Alten MD-Bericht / Maßnahmenbescheid hochladen → Sie bekommen
eine **Schließ-Liste**: welche QB-Items betroffen sind, welche Nachweise fehlen, was als Erstes zu tun ist."

- **Mechanik:** Upload (oder geführte Eingabe der Beanstandungspunkte) → Mapping auf Katalog-Items →
  To-do-Liste + „für jeden Punkt liefert QPR-2026 die passende Vorlage". E-Mail für Vollergebnis
  (= Lead-Capture). *(Wording-Guardrail von usp: „liefert Vorlage", nicht „erzeugt fertige Dokumente".)*
- **Warum stark:** Liefert den „Wir lösen genau dein akutes Problem"-Beweis, bevor 1 € fließt. Nutzt
  vorhandenes `item_code`-Schema (`untapped/wiederholungspruefung.md`, Feature 2).
- **Datenschutz-Flag:** Bescheide sind hochsensibel (Personenbezug möglich). No-Login-Variante **nur**
  mit geführter Eingabe der Punkte ODER mit klarem AVV-/Lösch-Hinweis bei Upload. Nicht ohne diesen Schutz live.

### 3.2 No-Login-Schnellcheck (präventiv) — Priorität 1

**Für Einzeldienst:** 5–8 Ja/Nein-Fragen über die 5 QB (ohne Konto) → „Ihr grober Ampelstand + die
3 wahrscheinlichsten Lücken" + CTA „Vollen Readiness-Check starten (kostenlos, 14 Tage)".

- **Warum stark:** Adressiert direkt das HEART-Problem — der Wert-Moment kommt **vor** der Registrierung
  und vor jedem Blocker. Senkt die Einstiegshürde, liefert eine warme Lead-Liste, ist messbar.
- **Bezug Audit-Ideen:** entspricht den dokumentierten Ideen „No-Login-Schnellcheck" und „Demo/Trial
  vor Login". Knüpft an #76 an (Trial ist da, aber erst nach Login erlebbar).

### 3.3 Sekundär (geringere Priorität)

- **QM-Siegel / öffentliche Verifikation** (bereits gebaut, Commit 2cd4d6d): als Trust-/Retention-Element
  und als „Beweis nach bestandener Prüfung" weiternutzen — eher Lead-Nurture als Top-of-Funnel.
- **Stichtag-Rechner / „Reicht meine Zeit noch?"** — kleiner Engagement-Hook, nur wenn Kapazität.

**Priorisierung Lead-Magnet:** 3.1 + 3.2 sind beide **S–M** und schlagen direkt auf das Kernproblem
(„Wert kommt zu spät") ein → höchste Wirkung × Aufwand. 3.1 zuerst für das akute Hoch-WTP-Segment.

---

## 4. Objection-Handling-Matrix

Top-Einwände aus Persona-Tests (`FAQ.astro`, R8-Befunde, `00-auswertung.md`) → Konter. Die FAQ deckt
einige bereits ab; ergänzt sind die conversion-kritischen, **noch nicht** oder schwach gekonterten.

| # | Einwand (O-Ton) | Konter (Kurzform) | Wo platzieren | Status heute |
|---|---|---|---|---|
| 1 | „80 € ist zu teuer für unseren kleinen Dienst." | „Eine externe Beraterstunde kostet mehr — und ist nicht rund um die Uhr da. 14 Tage testen, 30 Tage Geld zurück." | FAQ + Preis + Landing | teilweise (FAQ) — **Geld-zurück ergänzen** |
| 2 | „24 Monate Bindung = 1.920 €, das ist eine Wette." | „Geld-zurück-Versprechen + jederzeit exportierbar. Kein Lock-in: Sie wetten nichts, Sie testen." | Checkout + Preis | **Lücke** (R-B/R-C nötig) |
| 3 | „Ich kann nur per E-Mail buchen — kein Self-Service." | (kein Konter, sondern Fix R-A) | — | **Blocker** (R8-P1-1) |
| 4 | „Brauche ich das? Wir haben die letzte Prüfung bestanden." | „Die QPR ab 7/2026 ist kein Update — neue A/B/C/D-Logik, Ergebnisqualität, Fachgespräch gleichrangig. Frühere Erfahrung ≠ Garantie." | FAQ + Landing | gekontert (FAQ) |
| 5 | „Lohnt sich nicht mehr, Prüfung ist in 3 Wochen." | „Gerade dann: 15-Min-Check zeigt sofort, wo's brennt. Bei Maßnahmenbescheid: genau die Punkte schließen." | FAQ + Nachprüf-Landing | gekontert (FAQ) — **auf Nachprüfung zuspitzen** |
| 6 | „Ersetzt das mein QM-System?" | „Nein — Ergänzung speziell für die MD-Prüfung. Läuft neben Orgavision/myneva/roXtra." | FAQ | gekontert (FAQ) |
| 7 | „Sind meine (sensiblen) Daten sicher?" | „Server in DE, DSGVO, verschlüsselt, AVV nach Art. 28. Nicht an Kassen/MD/Verbände." | FAQ + Schnellcheck-Upload | gekontert (FAQ) — **am Upload wiederholen** |
| 8 | „Ich habe keine Zeit für ein neues Tool." | „Check 15 Min, Dokumente auf Knopfdruck, Mappe per Klick — spart mehr Zeit als es kostet." | FAQ | gekontert (FAQ) |
| 9 | „Software repariert nicht die gelebte Qualität (Fachgespräch!)." | „Stimmt — wir liefern Struktur, Nachweise und Vorbereitung aufs Fachgespräch. Den Rest leben Sie; wir machen es belegbar." | Nachprüf-Landing + FAQ | **Lücke** (Erwartungsmanagement, `untapped/wiederholungspruefung.md` Risiko) |
| 10 | „Im Krisenfall will ich einen Menschen, keine Software." (Nachprüfung) | „QPR-2026 beschleunigt — allein oder mit Ihrem Berater. Kein Ersatz, sondern Werkzeug." | Nachprüf- + Berater-Landing | **Lücke** |
| 11 | „Berater: 10 × 80 € ohne Vorteil — wozu der Kanal?" | „Partner-Tier mit Mengenkondition + flexibler Laufzeit; Sie liefern mehr Mandanten in gleicher Zeit." | Berater-Landing | **Lücke** (Pricing nötig) |

**Conversion-kritische Lücken (Priorität):** #3 (Fix R-A), #2 (R-B/R-C), #9/#10 (Erwartungsmanagement
für das Hoch-WTP-Segment — billige Copy, hohe Wirkung), #11 (Berater-Pricing).

---

## 5. Test-/Messplan

> Funnel-Hooks abgestimmt mit Teammate „ux" (`qm/audits/conversion/ux-funnel-formatierung.md`).
> ux ownt den **größten Onboarding-Hebel „Check-zuerst, Konto-später"**: Heute verlangt
> `/onboarding` (`apps/web/app/(auth)/onboarding/page.tsx`) Org-Daten + Konto + AGB, **bevor** je eine
> Ampel erscheint — der versprochene Gratis-Check liegt hinter der Registrierungswand. Das ist die
> on-Login-Variante derselben Wurzelursache, die mein Lead-Magnet (§3.2) off-Login angeht. Beide Tests
> messen denselben Hebel an zwei Stellen → unten als T3 (off-Login) + T8 (on-Login) geführt.

### 5.1 Funnel-Schritte (zu instrumentieren)

```
Landing-View (segment-getaggt)
  → Lead-Magnet-Start (Schnellcheck / Bescheid-Upload)
  → Lead-Magnet-Abschluss (Ergebnis gesehen)  ← erster Wert-Moment
  → E-Mail/Registrierung (Lead-Capture)
  → Readiness-Check abgeschlossen
  → erster „80 €-Moment" (Lücke → Vorlage erzeugt ODER Mappe erzeugt)  ← KERN-METRIK
  → Buchungs-Klick (Checkout gestartet)
  → Buchung abgeschlossen (Conversion)
```

Jeder Schritt mit `segment`-Tag (einzeldienst/nachpruefung/traeger/berater) + `source` (Kampagne).

### 5.2 Kern-Conversion-Metriken

| Metrik | Warum | Zielrichtung |
|---|---|---|
| **Time-to-Value** (Landing → erster Wert-Moment) | Das HEART-Kernproblem ist „Wert kommt zu spät" | senken (idealerweise < Lead-Magnet, d.h. vor Login) |
| **Reach-the-80€-Moment-Rate** (Trial-Nutzer, die mind. 1 Vorlage/Mappe erzeugen) | R8: dieser Moment wird verfehlt → `worth_80€` = nein | steigern |
| **Trial-to-Paid** je Segment | die eigentliche Conversion | steigern, segment-differenziert auswerten |
| **Checkout-Abbruchrate** | misst R-A-Wirkung (Self-Service) | senken |
| **Lead-Magnet-Completion** | misst, ob der No-Login-Wert zieht | steigern |
| **`worth_80€` / would_recommend** (Persona-Proxy) | bestehende HEART-Signale | Richtung halten/steigern |

### 5.3 A/B-Test-Hypothesen (priorisiert nach Wirkung × Aufwand)

| # | Hypothese | Variante A (Kontrolle) | Variante B | Primär-Metrik | Aufwand | Prio |
|---|---|---|---|---|---|---|
| T1 | Self-Service-Checkout > E-Mail-Anfrage | „buchen" → Mailto | „buchen" → Stripe-Checkout | Buchung abgeschlossen | M | **1** |
| T2 | Geld-zurück senkt die 1.920-€-Hürde | ohne Garantie | „30 Tage Geld zurück" auf Preis/Checkout | Trial-to-Paid, Checkout-Start | S | **1** |
| T3 | No-Login-Schnellcheck > „erst registrieren" | direkt Registrierung | Schnellcheck vor Registrierung | Lead-Capture-Rate, Time-to-Value | M | **1** |
| T4 | Nachprüf-Landing mit Frist-Frame > Präventiv-Frame | generische Landing | `/fuer/nachpruefung` mit Bescheid-CTA | Trial-Start (Segment) | S | **2** |
| T5 | Laufzeit-Framing: 12-Mt-Option vs. 24-Mt-Default | 24 Mt | 12 Mt sichtbar wählbar | Trial-to-Paid | M | **2** |
| T6 | Wert-vor-Preis-Subline (Einzeldienst) | „in wenigen Stunden prüfungsfähig" | „15 Min sehen, wo Sie stehen — ohne Risiko" | Lead-Magnet-Start | S | **2** |
| T7 | Geld-zurück-Wording: „ohne Begründung" vs. „bei Nichterfüllung" | bedingt | bedingungslos | Trial-to-Paid | S | **3** |
| T8 | **(ux-Owner)** Check-zuerst, Konto-später | Konto-Wand vor erster Ampel | erste Ampel sehen → dann registrieren | Onboarding-Start→Aha→Konto | M | **1** |
| T9 | **(ux)** Testimonial-Slot im Hero | ohne | mit Testimonial | Lead-Magnet-Start / Trial-Start | S | **3** |

**T3 + T8 sind komplementär:** T3 zieht den Wert **vor** die Landingpage-Registrierung (No-Login-Schnellcheck),
T8 entfernt die Konto-Wand **innerhalb** des Onboardings. Beide auf denselben Hebel — koordiniert auswerten,
damit sie sich in der Attribution nicht überlagern (ux ownt T8/T9).

**Disziplin:** Pro Test eine Hypothese, eine Primär-Metrik, vorab definierte Mindestlaufzeit/Stichprobe.
T1–T3 + T8 zuerst — sie schlagen direkt auf die drei Wurzelursachen aus §0 (Kaufpfad, Risiko, Wert-Timing).

### 5.4 Vor dem Testen: Voraussetzungen (sonst messen wir Müll)

1. **R8-P0-1 fixen** (Bestandsaufnahme 500) — sonst testet T1/T3 gegen ein kaputtes Kernfeature.
2. **Funnel-Events instrumentieren** (mit ux abgestimmt) — ohne Events keine Conversion-Daten.
3. **Mappe-Deckblatt füllen** (IK/Adresse, § 114 statt § 71 für 1a, R8-P2-1) — sonst untergräbt das
   erste vorzeigbare Ergebnis den Wert-Beweis, den wir gerade nach vorn ziehen.

---

## 6. Gesamt-Priorisierung (Wirkung × Aufwand, über alle Bausteine)

**Jetzt (S/M-Aufwand, schlägt direkt auf die Wurzelursachen):**
1. R8-P0-1-Blocker fixen (Voraussetzung für alles).
2. **Messaging-Guardrail live ziehen (S, sofort):** Solange die KI-Konzept-Vorlagen P0-blockiert sind,
   alle „erzeugt/generiert fertige Dokumente"-Claims auf „findet Lücken + liefert Vorlage" umstellen.
   Betrifft u.a. den **Live-Hero** (`Hero.astro`: „generiert fehlende Dokumente auf Knopfdruck") und den
   Mappe-„Entwurf erzeugen"-Wortlaut. (Owner: marketing/usp — hier nur als bindender Texthinweis vermerkt.)
3. R-A Self-Service-Checkout + R-D Post-Trial-Klarheit + R-B Geld-zurück (Risiko-Umkehr).
4. Lead-Magnet 3.1 (Bescheid-Schnellcheck) + 3.2 (No-Login-Schnellcheck).
5. Nachprüf-Landing (1.2) + Einzeldienst-Reframe (1.1).
6. Funnel-Instrumentierung (mit ux) → T1/T2/T3 + T8 starten.

**Als Nächstes (mittlerer Aufwand):**
7. Berater- + Träger-Landing als Lead/LOI-Capture (Feature folgt), Objection-Lücken #9–#11 als Copy.
8. R-C echte 12-Mt-Laufzeit-Option (T5).

**Größere Investition (L, mit Pilot/LOI absichern):**
9. Multi-Org/Mandanten-Fundament (Berater + Träger gemeinsam) — erst nach Pilot-LOI bauen.
10. Nachprüf-Modus als vollwertiges Feature (Bescheid-Mapping, Frist-Tracking, Vorher/Nachher-Mappe).

**Roter Faden:** Preis halten, **Risiko senken + Wert früher beweisen + nach Schmerz differenzieren.**
Das akute Nachprüfungs-Segment ist der schnellste Hebel zu zahlungsbereiten Kunden; der No-Login-Wert-Beweis
ist der breiteste Hebel gegen das „80 €-Zögern".
