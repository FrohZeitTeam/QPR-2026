# Design-, Corporate-Identity- & User-Psychologie-Audit

> Ganzheitliche Prüfung der visuellen Identität von QPR-2026 (Fröhlich Dienste): Designkonzept,
> Farbsystem, Typografie, Logo/Grafik, Bildsprache — und ihre **psychologische Wirkung** auf die
> kaufende Zielgruppe (Inhaber:innen/QMB, 40–60+, Vertrauensmarkt Pflege).
> Grundlage: Live-Screenshots (Landing, so-funktionierts, FAQ, Onboarding), Design-Tokens
> (`apps/web/app/globals.css`, `apps/marketing/src/styles/global.css`), Visual-Konzept
> ([docs/landingpage/01_visual-konzept.md](../../docs/landingpage/01_visual-konzept.md)). Stand 25.5.2026.

## Gesamturteil

Das **Designkonzept ist exzellent und psychologisch klug** (Leitsätze: „Vertrauen vor Funktion",
„Dringlichkeit ohne Panik", „Lesbarkeit über Ästhetik 40–60+", „kein Silicon-Valley-Look"). Die
**Umsetzung ist solide, aber an drei Stellen vom eigenen Konzept abgedriftet** — und genau diese
Abweichungen kosten Vertrauen in einem Markt, der nichts anderes kauft als Vertrauen.

## 🔴 Zentralbefund: drei divergierende Farbsysteme für eine Marke

Dieselbe „Marke" hat heute **drei** nicht abgestimmte Farbquellen — das ist die größte CI-Schwäche:

| Token | Konzept (Soll) | Marketing `global.css` | Web-App `globals.css` | Ampel.tsx (Hartwerte) |
|---|---|---|---|---|
| Primär-CTA | `#2471A3` (action-600) | `#2471A3` ✅ | **`#1a5276`** (= Konzept-*Hover*!) | — |
| Petrol-900 | `#0E3A4F` | `#0E3A4F` ✅ | **`#081c2c`** (dunkler) | — |
| Ampel grün | `#1E8449` | `#1E8449` ✅ | `#1e7040` | **`#2E8B57`** (4.25:1 ✗) |
| Ampel-Stufen | **A/B/C/D (4)** | A/B/C/D (4) ✅ | **nur 3** (grün/gelb/rot) | gelb `#C6892A` (2.99:1 ✗) |

**Folgen für die Psychologie:**
- **Marketing → App = sichtbarer Bruch.** Die Landing ist hell und einladend, das **App-Onboarding ist dunkel** (Petrol-Gradient-Hintergrund) — das **widerspricht direkt** dem Konzept-Prinzip „Keine Dark-Backgrounds … dunkle Flächen wirken bei dieser Zielgruppe abweisend". Der erste Eindruck *nach* dem Klick ist kühler/technischer als das Versprechen davor. Konsistenz ist selbst ein Vertrauenssignal — der Bruch signalisiert „weniger fertig".
- **CTA-Identität driftet:** Der Button, den der Nutzer auf der Landing als mittleres Action-Blau lernt, ist in der App das dunklere Petrol — der „Klick-Anker" verliert Wiedererkennung.
- **Die 4-stufige A/B/C/D-Ampel ist das Kern-Asset des Produkts** (das ganze QPR-Framing!) — die App reduziert sie auf **3 Farben** und verschmilzt C („Defizit mit Risiko", orange) mit D („eingetretener Schaden", rot). Damit unterschlägt das UI genau die Differenzierung, die das Produkt verkauft.
- **Kontrast-Bruch = Lesbarkeits-Bruch für 40–60+:** `Ampel.tsx`/`slot-labels.ts` nutzen `#2E8B57`/`#C6892A` (4.25:1 / 2.99:1) statt der **korrekten** Variablen in `globals.css` (`#1e7040` etc., ~WCAG-AA). Für die explizit priorisierte ältere Zielgruppe ist das kein reines A11y-Detail, sondern ein **Vertrauens-/Statuserkennungs-Problem** (Befund H6/D9 aus den anderen Audits — hier psychologisch eingeordnet).

→ **Eine einzige Token-Quelle** (Shared-Theme), aus der Marketing UND App lesen, behebt alles auf einen Schlag.

## Typografie ✅
**Inter, selbst-gehostet** (DSGVO-sauber, kein Google-Fonts-Request), fluide Skala, Body ≥16px für 40+.
Konsistent über Marketing und App. **Stärke — beibehalten.**

## Logo / Brand-Mark 🟠
Es gibt **kein echtes Logo** — nur eine Text-Wortmarke „QPR-2026" + `favicon.svg`. Für ein Produkt mit
**1.920-€-Commitment** wirkt eine reine Textmarke leicht „Prototyp". Empfehlung: eine schlichte Bildmarke
(z. B. Ampel-/Schild-Motiv, passt zum Ampel-USP) + ein **„von Fröhlich Dienste"-Endorsement-Lockup**
(die Mutter-Marke steht heute nur kleingedruckt im Footer als „Anbieter"). Endorsement = geliehene Seriosität.

## Bildsprache 🔴 (psychologisch wichtigste Lücke)
Das Konzept fordert ausdrücklich **echte Pflegebüro-Szenen** (kein Stock-Kitsch) — „Personen 40–60,
ambulant erkennbar". In Produktion ist davon **nichts** umgesetzt: Die Seite ist rein abstrakt/UI
(Dashboard-Mock, Icons, Farbflächen). **Im Vertrauensmarkt Pflege ohne ein einziges Gesicht** zu sein,
wirkt kühl und „techy" — es fehlt das „Menschen wie ich"-Signal (soziale Identifikation). Gerade die
ängstliche, überlastete Inhaberin braucht ein menschliches Gegenüber, kein reines Software-Interface.

## Trust-Elemente 🟠
Konzept plant named Testimonials, Verband-Logos, MD-Zulassungsnummer. Umsetzung: **keine** (leerer
Social Proof — vgl. UX-Befund C5). Bei hoher Kaufangst ist fehlender sozialer Beweis ein harter Blocker.
Positiv: Stichtag-**Amber**-Badge (`#FEF3C7`/`#92400E`) statt Alarmrot = „Dringlichkeit ohne Panik" korrekt umgesetzt; DSGVO/Hosting-DE-Badges vorhanden.

## User-Psychologie: die Angst-↔-Beruhigungs-Kurve 🟠
Der stärkste psychologische Befund: **Die Reihenfolge der Emotionen stimmt noch nicht.**
- Über der Falte dominieren **Countdown + „Kein C. Kein D." (Negation/Verlustangst) + ein Dashboard-Mock,
  der Handlungsbedarf/Amber zeigt** (Problem-Zustand). Das ist viel Angst-Stimulus auf den ersten Blick.
- Die Zielgruppe kauft aber **Ruhe/Rückendeckung** — der Nordstern aus der Inhaber-Brille ist „heute alles grün".
- Loss-Aversion *eröffnet* gut (Aufmerksamkeit), muss aber **schnell in Entlastung aufgelöst** werden:
  ein sichtbarer **grüner „Wir haben Sie abgesichert"-Payoff** über der Falte. Heute ist der grüne
  Lösungs-Zustand unterrepräsentiert; die Angst bleibt länger stehen als das Konzept-Prinzip
  „Dringlichkeit ohne Panik" eigentlich will.

Weitere psychologische Hebel:
- **Verarbeitungsflüssigkeit (Processing Fluency):** heller Grund, klare Hierarchie, Inter, viel Whitespace
  = wirkt vertrauenswürdiger. → Das **dunkle Onboarding** senkt genau diese Fluency im Moment der Konversion.
- **Autoritäts-/Konformitäts-Anker:** „MD-konform", §-Bezüge, amtliche Quelle = stark für QMB; gut platziert.
- **Farbpsychologie Petrol/Teal:** Kompetenz, Ruhe, Gesundheitsnähe — exzellente Grundwahl, konzeptkonform.

## Priorisierte Empfehlungen (Wirkung × Aufwand)

| # | Maßnahme | Wirkung | Aufwand |
|---|---|---|---|
| 1 | **Eine Token-Quelle** (Shared Design-Tokens für Marketing + App); App auf die korrekten Ampel-/CTA-Werte ziehen, `Ampel.tsx`-Hartwerte raus | behebt CI-Drift + WCAG (H6) auf einen Schlag | **S–M** |
| 2 | **4-stufige A/B/C/D-Ampel auch in der App** (C-Orange wieder rein) | Treue zum Kern-USP, Status klarer | S–M |
| 3 | **Onboarding hell** statt Petrol-Gradient (Konzept-Prinzip wiederherstellen) | erster App-Eindruck = ruhig/vertraut | S |
| 4 | **Grünen „abgesichert"-Payoff über die Falte** ziehen (Angst→Entlastung-Bogen) | direkter Conversion-/Vertrauenshebel | S–M |
| 5 | **Echte Menschen-Bildsprache** (ambulante Pflege, kein Kitsch) + 1–2 named Testimonials | soziale Identifikation, Wärme, Social Proof | M |
| 6 | **Bildmarke + „von Fröhlich Dienste"-Lockup** | Seriosität, Markenwiedererkennung | M |

## Eine-Zeile-Essenz
> Das Konzept weiß genau, dass hier **Vertrauen** verkauft wird — die Umsetzung verschenkt es an drei
> Stellen: **uneinheitliche Marken-Farben** (Marketing↔App↔Hartwerte), **kein menschliches Gesicht** im
> Vertrauensmarkt, und eine **Angst-Kurve, die zu spät ins Grüne auflöst**. Alle drei sind mit kleinem bis
> mittlerem Aufwand behebbar — und zahlen direkt auf die 80-€-Frage ein.
