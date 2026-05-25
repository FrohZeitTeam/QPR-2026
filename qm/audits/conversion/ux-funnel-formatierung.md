# UX, Funnel & Formatierung — Conversion-Bauplan QPR-2026

> Owner: „ux". Ziel: maximale Conversion der Landingpage für **ambulante Pflege- & Betreuungsdienste**
> (Inhaber:innen/PDL/QMB, 40–60+, unter Zeitdruck, oft mittelmäßige Monitore). Produkt: Readiness-Check
> für die neue MD-Qualitätsprüfung (QPR ab 1.7.2026), 80 € netto/Monat, 14 Tage testen.
> Grundlage: Ist-Code (`apps/marketing/src/pages/index.astro` + alle `src/components/*.astro`,
> `apps/web/app/(auth)/onboarding/page.tsx` + `(auth)/layout.tsx`), Audits `design-ci-psychologie.md`
> und Visual-Konzept-v2, Live-Abgleich `qpr.froehlichdienste.de`. Stand 25.5.2026.
>
> Die in meinem Auftrag genannte `ux-conversion.md` (Maßnahmen C1–C12) existiert im Repo **nicht** —
> ich referenziere die Befunde aus `design-ci-psychologie.md` (mit Audit-Kürzeln C5/H6) und prüfe alles
> direkt am Ist-Code. Wo ich auf C5 etc. verweise, ist das die dortige Quelle.

---

## 0. Kernthese (worauf alles einzahlt)

Die Seite ist handwerklich gut und psychologisch durchdacht — sie hat **drei Conversion-Lecks**, alle
am gleichen Punkt: **bewiesener Wert fehlt im Moment der Entscheidung.**

1. **Kein menschliches Gesicht / kein named Proof** im Vertrauensmarkt Pflege (Live bestätigt: „No customer
   testimonials or logos"). Die ängstliche, überlastete Inhaberin sieht kein „Menschen wie ich".
2. **Konto-Zwang vor Aha.** Der „Readiness-Check" wird auf der Landing als Gratis-Wert verkauft, aber
   `/onboarding` verlangt sofort Org-Daten + Konto + AGB-Häkchen, **bevor** der Nutzer je eine Ampel
   gesehen hat. Das Versprechen „in 15 Minuten wissen, wo Sie stehen" wird durch eine Registrierungswand
   blockiert. Größtes einzelnes Friction-Leck.
3. **Die Angst-Kurve hält oben.** Countdown + Stichtag-Banner + „Was sich ändert"/C-D-Folgen drängen früh;
   der grüne Entlastungs-Payoff ist zwar in der Hero (gut!), wird danach aber nicht wieder eingelöst.

Alles Weitere unten dient diesen drei Hebeln.

---

## 1. Optimale Seitenstruktur / Sektions-Reihenfolge

### Ist-Reihenfolge (`index.astro`)
Hero → TrustBlock (Problem+Beweis kombiniert) → Segmente → FeatureGrid → ThreeSteps → PriceTable → FAQ → CTABlock.

**Problem:** TrustBlock bündelt **zwei** Jobs (Sektion 2 „Was sich ändert" = Angst + Sektion 5 „Beweis").
Direkt nach der Hero kommt damit die geballte A/B/C/D-Angst-Tabelle + „Was C/D bedeutet" — die Angst-Kurve
steigt sofort wieder, statt die in der Hero erreichte Entlastung zu nutzen. Außerdem steht der **soziale
Beweis** (Segmente „aus der Praxis, 860 Menschen") erst auf Position 3 und ist als Fließtext versteckt.

### Soll-Reihenfolge (Above-the-fold-Bauplan + Bogen)

**Above the fold (1 Bildschirm, auch 1366×768):**
- Z1 Stichtag-Badge (faktisch, Amber — nicht Alarmrot). ✅ ist so.
- Z2 H1 grüner Payoff „… dass alles grün ist." ✅ ist so — **beibehalten, das ist der Nordstern.**
- Z3 Subline max. 2 Zeilen (siehe §2, aktuell zu lang).
- Z4 **Primär-CTA** + sekundärer Text-Link „Demo ansehen". ✅
- Z5 **Mini-Proof unter dem CTA** (1 Zeile, neu): „MD-konform · Server in Deutschland · 14 Tage ohne
  Kreditkarte". Trust direkt am Klick, nicht erst im Strip darunter.
- Rechts: Dashboard-Mock auf 92 % grün + „Prüfungsbereit"-Notiz. ✅ stark — **das ist der Zielzustand,
  den der Nutzer kauft.** Beibehalten.
- **NEU in die Hero-Karte: ein Testimonial-Streifen mit Avatar + einem echten Satz** (Pilot-Zitat mit
  Einwilligung). Das ist die wirksamste Stelle für soziale Identifikation (Visual-Konzept-v2 Punkt 3).
  → Slot-Koordination mit „wording"/„usp".

**Empfohlene Sektions-Reihenfolge darunter:**

| # | Sektion | Job | Emotion | Quelle |
|---|---|---|---|---|
| 1 | Hero + Social-Proof-Strip | Versprechen + Zielzustand zeigen | Angst→**Ruhe** | `Hero.astro` |
| 2 | **Segmente** (vorziehen) | „für mich gemacht" + Praxis-Proof | Identifikation | `Segmente.astro` |
| 3 | **Problem/Stakes** (aus TrustBlock lösen) | Warum jetzt, A/B/C/D erklären | kontrollierte Dringlichkeit | `TrustBlock.astro` Z1–101 |
| 4 | FeatureGrid | Lösung, USP Doku-Generator; Lücken-6/6- + Einzigartigkeits-Proof (usp) | Kompetenz | `FeatureGrid.astro` |
| 5 | **Differenzierung** (neue Komponente, usp §3) | „warum wir, nicht orgavision/MediFox/…" | Überlegenheit | neue `Differenzierung.astro` |
| 6 | ThreeSteps | Machbarkeit „in 1 Arbeitstag" | Entlastung | `ThreeSteps.astro` |
| 7 | **Beweis/Trust** (aus TrustBlock lösen) | Fachlich fundiert, DSGVO | Sicherheit | `TrustBlock.astro` Z103–192 |
| 8 | PriceTable | Preis nach bewiesenem Wert | Fairness | `PriceTable.astro` |
| 9 | FAQ (6) | Einwände räumen | Resterleichterung | `FAQ.astro` |
| 10 | CTABlock | letzter Absprung-Fang | Entschluss | `CTABlock.astro` |

**Proof-Point-Platzierung (Quelle: usp `qm/audits/conversion/usp-wettbewerb.md`):**
- Paradigmenwechsel-Beleg (9er-Stichprobe + Plausibilitätskontrolle) → Hero knapp (1 Satz) + Problem/Stakes (Detail).
- Lücken-6/6 + 1a/1b-/AKI/pHKP-Einzigartigkeit → FeatureGrid (Pos. 4).
- **Differenzierungstabelle als eigene Komponente, Pos. 5** (zwischen FeatureGrid und ThreeSteps).
  **Anforderung an die Komponente:** mobil als gestapelte Karten statt breiter Tabelle (40+, schmale Screens),
  max. 4–5 Spalten, kein horizontaler Scroll. → usp baut die Komponente.

**Zwei konkrete Eingriffe:**
- **`TrustBlock.astro` in zwei Komponenten splitten** (`ProblemBlock` + `TrustBlock`), damit der Beweis
  *nach* der Lösung steht statt direkt nach der Hero. Heute klebt Angst an Position 2.
- **Segmente vor Problem ziehen:** „Aus der Praxis entwickelt … 860 betreute Menschen" ist der einzige
  echte Proof — er gehört früh und sichtbar, nicht als grauer Fließtext (siehe §4).

**Emotionsbogen-Regel:** Jede Angst-Sektion (3) muss von einer Entlastungs-Sektion (4/5) gefolgt werden.
Nie zwei Angst-Reize hintereinander.

---

## 2. Formatierungs-Regeln für Scanbarkeit (40+, schwache Monitore)

Die Zielgruppe scannt im **F-Muster**: erste 2 Zeilen jeder Sektion + linke Kante + Hervorhebungen.
Danach richten sich diese Regeln.

**Schriftgröße & Lesbarkeit**
- Body ≥ 16px (1rem). ✅ ist gegeben (Inter selbst-gehostet). **Subline-Body 1.0625–1.125rem ist gut.**
- **Problem:** viele Detail-Texte stehen auf `0.875rem` (14px) — Feature-Bullets, Card-Subtexte,
  Footer-Notizen. Für 40–60+ auf mittelmäßigen Monitoren ist 14px die Untergrenze; alles, was *gelesen
  werden soll* (nicht nur Meta/Disclaimer), auf **mind. 0.9375rem (15px)** anheben. Betrifft
  `FeatureGrid.astro` Bullets, `Segmente.astro` Card-Text, `ThreeSteps.astro` Card-Text.
- Kontrast: `--color-neutral-400` für Lese-Text vermeiden (zu hell). Nur für echte Meta-Labels nutzen.
  (deckt sich mit H6-Kontrastbefund im Design-Audit.)

**Absatzlänge & Zeilen**
- Absätze max. **3 Zeilen**, dann Umbruch oder Bullet. Zeilenlänge **48–65ch** — ist über `max-width`
  meist eingehalten ✅. Die **Hero-Subline** (`Hero.astro` Z92–98) ist mit ~4 Sätzen / 6 Zeilen zu lang
  für Above-the-fold → auf **max. 2 Sätze** kürzen (Detail „vom Dienst bis zum Träger / Berater" wandert
  in Segmente). Koordination mit „wording".
- Der CTABlock-Subline (`CTABlock.astro` Z13) ist ein 4-Satz-Block → kürzen.

**Bullets statt Fließtext**
- „Was C/D bedeutet" ist bereits Bullet-Liste ✅. Übertragen auf: PriceTable-`desc` (heute Fließtext
  über dem Preis) → in 3 Stichpunkte. FAQ-Antworten dürfen Fließtext bleiben (werden bewusst aufgeklappt).

**Hervorhebungen (sparsam, gezielt)**
- `<strong>` nur für **Entscheidungs-Anker** (Preis, „kostenlos", „Server in Deutschland", „A/B/C/D",
  „1 Arbeitstag"). Heute teils gut, teils inflationär (Subline hat 2× strong eng beieinander). Faustregel:
  **max. 1 Hervorhebung pro 2 Zeilen**, sonst verliert sie Wirkung.
- Section-Label (`section-label`) als Orientierungsanker oben jeder Sektion ✅ — beibehalten, das stützt
  das F-Muster-Scannen.

**Mobile / Touch (≈40–50 % der Zielgruppe via Smartphone)**
- Hero stapelt Visual über Text (`order:-1` Z294) — gut, der Zielzustand wird zuerst gesehen ✅.
- **Tap-Targets ≥ 44px**: Header-CTA ist auf `padding:10px 20px` reduziert (`Header.astro` Z119) — auf
  Mobile prüfen, ob ≥44px Höhe. FAQ-`<summary>` braucht genug Tap-Fläche (Padding der Card reicht meist).
- Countdown-Einheiten (`Hero.astro`) auf sehr schmalen Screens auf eine Zeile zwingen, nicht umbrechen.
- Social-Proof-Strip wird mobil zur Spalte ✅.

---

## 3. CTA-Strategie (Anzahl / Platzierung / Wording-Slots)

**Ein Primär-Ziel, eine Farbe, ein Wording-Kern.** Heute zeigt der Code **mind. 6** Primär-CTAs mit
**4 verschiedenen Texten** — das verwässert den Klick-Anker (Processing-Fluency-Verlust).

Ist-Wordings (Fundstellen):
- „Kostenlos starten — Readiness-Check" (`Hero.astro` Z107)
- „Jetzt Readiness-Check starten — kostenlos" (`TrustBlock.astro` Z97)
- „Jetzt starten — kostenloser Einstieg" (`ThreeSteps.astro` Z117)
- „14 Tage kostenlos testen" (`PriceTable.astro` Z19)
- „Jetzt kostenlos starten — Readiness-Check in 15 Minuten" (`CTABlock.astro` Z14)
- „Jetzt starten" (Header Z121)

**Soll — 5 CTA-Slots, konsistent:**

| Slot | Ort | Funktion | Wording-Vorschlag (final mit „wording") |
|---|---|---|---|
| CTA-1 | Header (sticky) | Dauer-Anker | „Kostenlos starten" |
| CTA-2 | Hero | Haupt-Conversion | **„Kostenlos starten — Readiness-Check"** (Leit-Wording) |
| CTA-2b | Hero sekundär | low-commit Pfad | „Demo ansehen →" (Text-Link, ✅ vorhanden) |
| CTA-3 | nach ThreeSteps | „jetzt ist klar, dass es machbar ist" | identisch zu CTA-2 |
| CTA-4 | PriceTable | Kauf-Moment | „14 Tage kostenlos testen →" |
| CTA-5 | CTABlock (final) | Absprung-Fang | „Kostenlos starten — in 15 Minuten Klarheit" |

**Regeln:**
- **Den CTA aus `TrustBlock` (Problem-Sektion, Z96) streichen** — direkt nach dem Angst-Block ist die
  Conversion-Bereitschaft niedrig; der Nutzer hat den Wert noch nicht gesehen. CTA gehört nach Lösung+Schritte.
- **Ein Verb** durchziehen („starten"), nicht mischen mit „testen"/„Einstieg". Ausnahme: PriceTable, wo
  „testen" zum Preis-Kontext passt.
- Sekundärer „Demo ansehen"-Pfad **überall mitführen** für Nutzer, die nicht sofort ein Konto wollen
  (deckt das Konto-Friction teilweise ab, bis Slot in §5 gelöst ist).
- **Konsistente CTA-Farbe** `--color-action-600 #2471A3`. CTABlock nutzt sie ✅; sicherstellen, dass
  `.btn-primary` global denselben Wert hat (Design-Audit: drei divergierende Farbquellen). **Token-Owner =
  Design / team-lead** (nicht „usp" — Design-Token sind außerhalb USP-Scope). Inhaltlicher Konsens mit „usp":
  ein Klick-Anker-Farbwert über Landing→App.

---

## 4. Trust-Signal-Platzierung (Priorität + Ort)

Reihenfolge nach psychologischer Hebelwirkung im Vertrauensmarkt:

| Prio | Signal | Soll-Ort | Ist | Maßnahme |
|---|---|---|---|---|
| 1 | **Named Testimonial + Gesicht/Avatar** (Pilot-PDL, echtes Zitat + Einwilligung) | **in der Hero-Karte**, above the fold | **fehlt** (Live bestätigt); **kein freigegebenes echtes Zitat in den Quellen** (usp) | Slot anlegen. Echtes Zitat = Freigabe durch team-lead/Inhaber nötig. **Persona-Zitate sind tabu (erfundener Claim).** Fallback bis Freigabe → Prio 1b. Größter Conversion-Hebel. |
| 1b | **Fallback-Proof** statt Fake-Testimonial: „Im internen Praxistest 6/6 echte Lücken erkannt" | gleicher Hero-Slot | usp §2 | Nur falls kein echtes Zitat: **explizit als interner Praxistest gekennzeichnet** ausliefern, nie als Kundenstimme. |
| 2 | **„Aus der Praxis · ~860 betreute Menschen"** (von usp als belastbar bestätigt) | als **eigener Proof-Block** früh (Segmente Pos. 2) | versteckt als grauer Fließtext `Segmente.astro` Z19–23 | Aus dem Fließtext herausheben: eigene Karte mit Zahl groß. **NUR als Herkunfts-/Authentizitäts-Proof framen** („wir kennen die MD-Prüfung aus eigener Betreiber-Erfahrung"), **nicht** als Kunden-/Traction-Zahl umdeuten. |
| 3 | **MD-konform / QPR-Richtlinie 2026** | unter Hero-CTA (Mini-Proof Z5) + Beweis-Sektion | nur als Badge in Hero + TrustBlock | Mini-Proof-Zeile direkt unter CTA ergänzen. |
| 4 | **DSGVO · Hosting Deutschland · AVV** | Beweis-Sektion + Footer | ✅ vorhanden (`TrustBlock`, Footer) | beibehalten; AVV-Hinweis nicht erst im Onboarding (siehe §5). |
| 5 | **„von Fröhlich Dienste"** Endorsement | neben Logo (Header) + Footer | ✅ klein im Header (`Header.astro` Z70–72) | etwas prominenter als Endorsement-Lockup (Design-Audit). |

**Wichtig:** Keine erfundenen Kundenzahlen — TrustBlock arbeitet bereits sauber mit sachlichen Fakten
statt Fake-Logos ✅. Das **eine echte Zitat** (Prio 1) ist der Hebel, nicht eine Logo-Wand.
Bis ein echtes Testimonial mit Einwilligung vorliegt: **Platzhalter-Slot bauen, leer ausliefern** statt
Stock-Kitsch — Koordination mit „wording"/„usp" über Inhalt und Freigabe.

---

## 5. Friction-Removal: Landing → Onboarding → Aha

Der kritischste Funnel-Abschnitt. Heutiger Pfad: Landing-CTA → `/onboarding` → **2-Step-Wand**
(Org-Daten + Konto + AGB) → Dashboard. Der versprochene „kostenlose Readiness-Check in 15 Minuten"
ist erst **hinter** der Registrierung sichtbar.

**F1 — Konto-Zwang vor Aha (höchste Prio).**
`onboarding/page.tsx`: Step 1 verlangt Org-Name + Prüfteil (+ optional IK/Adresse), Step 2 verlangt
Name/E-Mail/Passwort/AGB **bevor** je eine Ampel erscheint. Das widerspricht dem Landing-Versprechen.
→ **Empfehlung:** „Readiness-Check zuerst, Konto später." Nutzer wählt Prüfteil 1a/1b, beantwortet ein
paar Leitfragen, **sieht eine erste Ampel/Teil-Auswertung (= Early Win/Aha)** — und wird *dann* zum
Speichern/Export zur Registrierung geführt. Reduziert die Hürde vor dem Wert-Moment drastisch.
Falls voller Anonym-Flow zu teuer: mindestens den **Demo-/Vorschau-Pfad** prominent (CTA-2b) halten, der
eine ausgefüllte Beispiel-Ampel zeigt, ohne Konto.

**F2 — Step 1 zu schwer.**
Org-Name + Prüfteil sind nötig; IK-Nummer/Straße/PLZ/Ort sind als „optional" markiert ✅ — aber ihre
bloße Präsenz auf dem **ersten** Schritt signalisiert „Verwaltungsformular", nicht „Check". Diese Felder
**hinter den Aha-Moment** verschieben (werden ohnehin erst für die Mappe/Deckblatt gebraucht).
→ Step 1 idealerweise: nur Prüfteil-Auswahl + (optional) Dienstname.

**F3 — Onboarding-Hintergrund.**
Audit warnte vor dunklem Petrol-Onboarding. **Ist-Stand: bereits hell** —
`(auth)/layout.tsx` nutzt `bg-gradient-to-br from-petrol-50 via-white to-petrol-50`. **Das ist gut und
konzeptkonform — nicht anfassen.** (Befund im Audit ist hier offenbar bereits behoben; bitte verifizieren,
dass die *Live*-App das auch zeigt — Hook für „strategie".)

**F4 — Reibungs-Detail im Konto-Step.**
- AVV-Amber-Box (`page.tsx` Z316) im Registrier-Formular erhöht die gefühlte Komplexität im Klick-Moment.
  Inhaltlich richtig (DSGVO), aber **nach** dem Konto-Erstellen unter „Konto → Recht & Daten" ausreichend;
  im Formular auf eine knappe Zeile reduzieren.
- Passwort „mind. 10 Zeichen" + AGB-Pflicht-Häkchen sind okay; Submit-Button bleibt bis Häkchen disabled ✅.
- Progress-Anzeige „Schritt 1/2" ist vorhanden ✅ und sollte bei einem Check-zuerst-Flow den **Wert-Schritt**
  als ersten Schritt zeigen („1 Check · 2 Ergebnis · 3 Speichern"), nicht „1 Organisation".

**F5 — Trust-Kontinuität über die Grenze.**
Marketing-CTA-Blau (`#2471A3`) muss in der App derselbe sein (App nutzt teils dunkleres Petrol als CTA —
Design-Audit-Befund). Sonst verliert der gelernte Klick-Anker Wiedererkennung. → Owner Design/„usp".

**Early-Win-Definition (was „Aha" hier heißt):** Der Nutzer sieht **eine grüne/gemischte Ampel zu seinem
eigenen Dienst**, bevor er bezahlt oder vollständig registriert. Das ist der Moment, der die 80-€-Frage
beantwortet — heute liegt er hinter der Wand.

---

## 6. Fundstellen-Index (Maßnahme → Datei)

| Maßnahme | Datei / Zeile |
|---|---|
| Hero-Subline kürzen (2 Sätze) | `apps/marketing/src/components/Hero.astro` Z92–98 |
| Mini-Proof-Zeile unter CTA | `Hero.astro` nach Z113 (CTA-Gruppe) |
| Testimonial-Slot in Hero-Karte | `Hero.astro` Dashboard-Block Z137–251 |
| TrustBlock splitten (Problem ↔ Beweis) | `TrustBlock.astro` Z5–101 (Problem) / Z103–192 (Beweis) |
| CTA aus Problem-Sektion entfernen | `TrustBlock.astro` Z96–98 |
| Segmente vorziehen + Praxis-Proof hervorheben | `index.astro` Z25; `Segmente.astro` Z19–23 |
| CTA-Wording vereinheitlichen | Hero Z107, TrustBlock Z97, ThreeSteps Z117, PriceTable Z19, CTABlock Z14, Header Z121 |
| Detail-Text auf ≥15px | `FeatureGrid.astro` Bullets Z57–66; `Segmente.astro` Z37–60; `ThreeSteps.astro` Z44–93 |
| Sektions-Reihenfolge | `index.astro` Z16–40 |
| Konto-zuerst → Check-zuerst | `apps/web/app/(auth)/onboarding/page.tsx` Z30–87, Step-Logik Z100–123 |
| Optionale Org-Felder nach hinten | `onboarding/page.tsx` Z144–188 |
| AVV-Box im Formular kürzen | `onboarding/page.tsx` Z315–321 |
| Onboarding-Hintergrund (bereits hell ✅) | `apps/web/app/(auth)/layout.tsx` |

---

## 7. Priorisierung (Wirkung × Aufwand)

| Prio | Maßnahme | Wirkung | Aufwand |
|---|---|---|---|
| 1 | **Check-zuerst, Konto-später** (Early Win vor Registrierung) | sehr hoch | M–L |
| 2 | **Testimonial + Gesicht in Hero** | hoch | S (Slot) + Inhalt |
| 3 | **TrustBlock splitten, Reihenfolge fixen** (Angstbogen) | hoch | S |
| 4 | **CTA-Wording/Farbe vereinheitlichen, Problem-CTA raus** | mittel-hoch | S |
| 5 | **Praxis-Proof (860) sichtbar machen** | mittel | S |
| 6 | **Schriftgrößen ≥15px, Subline kürzen** | mittel (40+) | S |

---

## Eine-Zeile-Essenz
> Die Seite verkauft „kostenlos in 15 Min. wissen, wo Sie stehen" — liefert den Beweis aber erst **hinter**
> Registrierungswand, **ohne Gesicht** und mit einer **Angst-Kurve, die nach der Hero wieder hochzieht**.
> Beweis nach vorn (Testimonial in die Hero, Early-Win-Ampel vor das Konto), Angst nach hinten,
> CTAs auf einen Anker reduzieren — das sind die drei Klicks zur 80-€-Antwort.
