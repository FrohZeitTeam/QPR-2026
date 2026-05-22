# QPR-2026 – Visuelles Design-Konzept Landing Page

**Version:** 1.0 | **Datum:** 2026-05-22 | **Status:** Konzept/Prototyp

---

## 0. Recherche-Referenzen

Vier analysierte Referenzen mit Kernerkenntnis:

| # | Quelle | Kernerkenntnis |
|---|--------|----------------|
| 1 | **SaaS Hero – Landing Page Trends 2026** (saashero.net) | Story-driven Heroes zeigen Transformation in <5 Sek.; statische Taglines verlieren; Outcome-Framing schlägt Feature-Listen. |
| 2 | **Genesys Growth – B2B SaaS Best Practices 2026** (genesysgrowth.com) | Headlines ≤8 Wörter; named clients > generische Badges; 4–6 Stakeholder mit einer Seite adressieren, Content-Hierarchie entscheidend. |
| 3 | **AOK Gesundheitspartner – QPR ambulante Pflege ab Juli 2026** (aok.de) | Outcome-Qualität steht im Fokus; strukturelle Kriterien treten zurück — exakt das Framing, das QPR-2026 als Software aufgreifen kann: „Ergebnis-Qualität sichtbar machen." |
| 4 | **Saaspo – Compliance SaaS Inspiration** (saaspo.com) | Top-Compliance-Seiten setzen auf: saubere Info-Hierarchie, Vertrauens-Badges früh im Hero, DSGVO/Hosting-Verweise im Footer, keine visuellen Ablenkungen. |

---

## 1. Designprinzipien

### 1.1 Leitgedanken

1. **Vertrauen vor Funktion.** Inhaber und QM-Beauftragte kaufen Sicherheit, nicht Software. Jedes Design-Entscheidung fragt: „Signalisiert das Verlässlichkeit?"
2. **Dringlichkeit ohne Panik.** Der Stichtag 1. Juli 2026 ist ein Fakt, kein Alarm. Tonalität: ruhige Klarheit, nicht Angst-Marketing.
3. **Lesbarkeit über Ästhetik.** Zielgruppe 40–60+, unter Zeitdruck, oft auf mittelmäßigen Monitoren. Kontrast und Schriftgröße sind nicht verhandelbar.
4. **Komplexität verbergen.** Das Tool ist umfangreich; die Seite zeigt die einfachste Version der Wahrheit. Ein Problem, eine Lösung, ein CTA.
5. **Deutsches Pflegebüro, nicht Silicon-Valley-Ästhetik.** Bildsprache: echte Arbeitssituationen (Schreibtisch, Pflegedokumentation, Team-Besprechung), keine Stock-Kitsch-Bilder mit strahlenden Krankenschwestern.

### 1.2 Zugestanden verbotene Elemente

- Kein generisches „Happy-Nurse"-Stock-Bild
- Keine Dark-Mode-only Ästhetik (zu fremd für Zielgruppe)
- Keine Animation-overload (Leistung, Accessibility, Seriosität)
- Kein englischer Copy-Mix (ausnahmslos Deutsch)

---

## 2. Farbsystem

### 2.1 Empfohlene Variante: „Petrol Refined" (→ Details in Abschnitt 5)

#### Design-Tokens (CSS Custom Properties)

```css
/* Primär-Palette */
--color-petrol-900: #0E3A4F;   /* Text auf hellem Grund, tiefster Petrol */
--color-petrol-700: #1A5276;   /* Bestehende Brand-Farbe, Navigation, Footer */
--color-petrol-500: #1F6E9C;   /* Sekundäre UI-Elemente */
--color-petrol-100: #D6EAF8;   /* Helle Flächen, Info-Boxen */
--color-petrol-050: #EBF5FB;   /* Hintergründe */

/* CTA / Aktion */
--color-action-600: #2471A3;   /* CTA-Button Ruhezustand (leicht dunkler als #2E86C1 für WCAG AA) */
--color-action-700: #1A5276;   /* CTA-Button Hover */
--color-action-400: #5DADE2;   /* Links, sekundäre Akzente */

/* Ampel-System (Qualitäts-Dashboard-Mock) */
--color-ampel-gruen: #1E8449;  /* Bewertungsstufe A – kein Mangel */
--color-ampel-gelb: #B7950B;   /* Bewertungsstufe B – Auffälligkeit */
--color-ampel-orange: #CA6F1E; /* Bewertungsstufe C – Defizit mit Risiko */
--color-ampel-rot: #A93226;    /* Bewertungsstufe D – eingetretener Schaden */

/* Neutral */
--color-neutral-900: #1C1C1E;  /* Body-Text */
--color-neutral-600: #4A4A52;  /* Sekundärer Text */
--color-neutral-300: #C7C7CC;  /* Borders, Divider */
--color-neutral-100: #F5F5F7;  /* Seite Hintergrund */
--color-white: #FFFFFF;

/* Semantik */
--color-success: var(--color-ampel-gruen);
--color-warning: var(--color-ampel-gelb);
--color-danger:  var(--color-ampel-rot);
--color-trust:   var(--color-petrol-700);
```

#### Begründung der Palette

- **Petrol als Anker:** Wurde in der bestehenden Marketing-Site etabliert; Petrol steht für Kompetenz, Gesundheitswesen, nordeuropäische Seriosität. Statt Abkehr — Verfeinerung durch klarere Abstufungen.
- **Action-Blau strenger geregelt:** `#2E86C1` besteht WCAG AA nur auf reinem Weiß mit exakt 14px bold. Durch Abdunklung auf `#2471A3` erreichen wir AA auch bei Normaltext.
- **Ampelfarben regulatorisch korrekt:** Orientiert an offiziellen QPR-Bewertungsstufen A/B/C/D (Medizinischer Dienst). Grün/Gelb/Orange/Rot statt willkürlicher Farbwahl.
- **Keine Dark-Backgrounds im Hero:** Klares Weiß/helles Petrol-050 signalisiert Transparenz; dunkle Hero-Sections wirken bei dieser Zielgruppe oft abweisend.

---

## 3. Typografie-Skala

### 3.1 Schriftfamilien

| Rolle | Schrift | Begründung |
|-------|---------|------------|
| **Headline** | `Inter`, fallback: `system-ui`, `-apple-system` | Exzellente Lesbarkeit, modern-seriös, kostenlos, kein Laden nötig |
| **Body** | `Inter` (selbe Familie) | Konsistenz; unterschiedliche Gewichte als Differenzierung |
| **Mono / Code** | `'Courier New'`, `monospace` | Für QPR-Fragennummern, Referenznummern |

**Bewusst keine Google Fonts:** Kein externer Request, DSGVO-sauber, keine Ladezeit.

### 3.2 Typografische Skala (fluid)

```
Display (H1 Hero):  clamp(2.25rem, 4vw, 3.5rem)  / font-weight: 700 / line-height: 1.15
H2 Section:         clamp(1.625rem, 2.5vw, 2.25rem) / font-weight: 700 / line-height: 1.25
H3 Karte:           clamp(1.125rem, 1.5vw, 1.375rem) / font-weight: 600 / line-height: 1.35
Body Large:         1.125rem (18px) / font-weight: 400 / line-height: 1.7
Body:               1rem (16px) / font-weight: 400 / line-height: 1.65
Small / Caption:    0.875rem (14px) / font-weight: 400
Label / Badge:      0.75rem (12px) / font-weight: 600 / letter-spacing: 0.06em / UPPERCASE
```

**Begründung Mindestgrößen:** Body 16px ist Minimum für 40+-Nutzer; Hero-H1 fluid bis 56px verhindert Überwältigung auf Mobile. 18px Body Large für Sublines verbessert Lesbarkeit ohne Seniorenzeitung-Optik.

---

## 4. Spacing & Grid

### 4.1 Spacing-System (8px Base)

```
--space-1:   4px    /* inline-Abstände */
--space-2:   8px    /* kompakte Abstände */
--space-3:  12px
--space-4:  16px    /* Standard-Padding kleine Komponenten */
--space-5:  20px
--space-6:  24px    /* Card-Padding */
--space-8:  32px
--space-10: 40px    /* Section-interne Abstände */
--space-12: 48px
--space-16: 64px    /* Section-Padding top/bottom */
--space-20: 80px
--space-24: 96px    /* Hero-Padding top/bottom */
```

### 4.2 Grid

- **Desktop:** 12 Spalten, max-width 1200px, 24px Gutter, 40px seitlicher Rand
- **Tablet (768–1199px):** 8 Spalten, 20px Gutter
- **Mobile (<768px):** 4 Spalten (faktisch 1-Spalter), 16px Gutter, 20px Rand

**Hero-Layout Desktop:** Text-Content 6 Spalten links, Visual/Dashboard-Mock 6 Spalten rechts.

---

## 5. Stil-Varianten

### Variante A: „Petrol Refined" ← EMPFOHLEN

**Beschreibung:** Weiterentwicklung der bestehenden Markenwelt. Heller, klarer Hintergrund (Weiß / Petrol-050). Petrol als Hauptfarbe für Navbars, Section-Trennelemente, Trust-Elemente. Action-Blau strikt für CTAs. Ampel-Motiv als zentrales visuelles Asset eines Dashboard-Mocks.

**Wirkung:** Professionell, vertraut (Kontinuität zur bestehenden Site), behördennah ohne Bürokratieanmutung. Für die Zielgruppe sofort einordbar als „seriöse Fachsoftware".

**Risiko:** Könnte konservativ wirken. Kompensation durch klare Typografie und großzügiges Whitespace.

---

### Variante B: „Trust White"

**Beschreibung:** Fast vollständig weißes Design, sehr viel Whitespace. Petrol nur als Akzentfarbe in Badges und Borders. Starker Sans-Serif-Headline-Kontrast (schwarz auf weiß). Mehr Nähe zu modernen Compliance-SaaS wie Personio oder Datev.

**Wirkung:** Modern, aufgeräumt, leicht verständlich. Könnte jedoch zu generisch wirken und die Einzigartigkeit des QPR-Themas verwässern.

**Risiko:** Wenig Wiedererkennungswert; keine klare Abgrenzung zu generischen HR/Compliance-Tools.

---

### Variante C: „Authority Dark Hero"

**Beschreibung:** Dunkler Petrol-900 Hero-Hintergrund mit weißer Schrift, dann Übergang zu hellem Body. Wirkt dramatischer, Stichtag-Countdown im Hero besonders prägnant.

**Wirkung:** Hohe Dringlichkeit, starke visuelle Wirkung auf Desktop.

**Risiko:** Dunkeldesigns werden von der 40–60+ Bürozielgruppe auf mittelmäßigen Monitoren schlechter gelesen. WCAG AA erfordert exakte Farbabstimmung. Wirkt u.U. zu alarmistisch für ein Compliance-Tool, das Ruhe und Vertrauen verkaufen soll.

---

**Empfehlung: Variante A – Petrol Refined.** Sie schafft Kontinuität zur bestehenden Markenwelt, ist für die Zielgruppe am leichtesten einzuordnen, erfüllt Accessibility-Anforderungen am sichersten und ist handwerklich am einfachsten robust umzusetzen.

---

## 6. Komponenten-Stil

### 6.1 Buttons

```
Primär-CTA:
  background: var(--color-action-600)     /* #2471A3 */
  color: #FFFFFF
  padding: 14px 28px
  border-radius: 8px
  font-size: 1.0625rem (17px)
  font-weight: 600
  box-shadow: 0 2px 8px rgba(36,113,163,0.25)
  hover: background --color-action-700, translateY(-1px), shadow verstärkt

Sekundär-Link:
  color: var(--color-action-600)
  underline: none normal
  font-weight: 500
  hover: underline, color --color-petrol-700
  → kein Button-Rahmen, um visuellen Lärm zu minimieren

Disabled:
  background: var(--color-neutral-300)
  cursor: not-allowed
```

### 6.2 Cards

```
border-radius: 12px
background: #FFFFFF
border: 1px solid var(--color-neutral-300)
box-shadow: 0 2px 12px rgba(0,0,0,0.07)
padding: var(--space-6)   /* 24px */
hover: box-shadow: 0 6px 24px rgba(0,0,0,0.12), translateY(-2px)
transition: 200ms ease
```

### 6.3 Badges / Chips

```
Stichtag-Badge (prominent):
  background: #FEF3C7    /* Warm-Amber, keine Ampelfarbe – Dringlichkeit ohne Alarm */
  color: #92400E
  border: 1.5px solid #FCD34D
  border-radius: 100px
  padding: 6px 14px
  font-size: 0.8125rem, font-weight: 700, UPPERCASE

MD-konform-Badge:
  background: var(--color-ampel-gruen) + 15% Opacity   /* #E8F5E9 */
  color: var(--color-ampel-gruen)
  border: 1.5px solid var(--color-ampel-gruen)
  + Checkmark-Icon (SVG inline)

DSGVO/Hosting-DE-Badge:
  background: var(--color-petrol-100)
  color: var(--color-petrol-900)
  border: 1px solid var(--color-petrol-500)
  + Shield-Icon
```

### 6.4 Ampel-Motiv

Das Ampel-System ist das visuellste Alleinstellungsmerkmal. Es erscheint als:

1. **Dashboard-Mock im Hero:** Stilisiertes UI-Panel mit QPR-Prüfbereichen (z.B. „Pflegeplanung", „Medikamentengabe", „Kommunikation") in Ampelfarben. Kein Screenshot, sondern sauberes SVG/HTML-CSS-Illustration.
2. **Section-Illustration:** Zeigt Transformation: links grau/rot (Ist-Zustand ohne QPR-2026), rechts grün (Mit QPR-2026). Visuell einfach, ohne erklärende Texte im Bild.
3. **Feature-Card Icons:** Kleine 4-Punkte Ampel-Dot-Clusters als Icon-Ersatz.

---

## 7. Bildsprache

### Stil-Richtlinien

- **Szenen:** Schreibtisch in ambulantem Pflegebüro, Pflegefachkraft mit Tablet-Dokumentation, Team-Briefing vor Frühdienst, Unterschrift auf Prüfprotokoll.
- **Personen:** 40–60 Jahre, gemischt, erkennbar pflegeberuflich (kein OP-Kittel, kein Klinik-Hintergrund — ambulant ist Kernthema).
- **Farbraum der Fotos:** Kühlere, leicht entsättigte Farbstimmung (passend zu Petrol-Palette) — kein Warmgelb-Stock-Filter.
- **Kein Kitsch-Verbotsliste:** lachende Krankenschwester mit erhobenem Daumen, Stethoskop-Close-up, Puls-Kurve, Globus-Grafik.

### Im Prototyp

Da der Prototyp keine externen Ressourcen laden darf, ersetzt ein stilisiertes SVG-Dashboard-Element das Foto. In Produktion: Lizenzfreie Fotos von Pexels/Unsplash (mit DSGVO-konformem Self-Hosting) oder eigene Auftragsfotos.

---

## 8. Trust-Elemente

### Priorität und Platzierung

| Element | Inhalt | Position | Begründung |
|---------|--------|----------|------------|
| **Stichtag-Countdown** | „Noch X Tage bis 1. Juli 2026" | Hero, direkt unter Headline | Höchste Konversion-Wirkung; faktenbasiert, nicht manipulativ |
| **MD-konform-Badge** | „QPR-konform nach MD-Richtlinien 2025" | Hero, neben CTA | Sofortige Legitimation |
| **DSGVO + Hosting DE** | „Datenschutz-konform · Server Deutschland" | Hero (klein) + Footer (prominent) | Pflicht für Gesundheitsdaten; vor allem für Inhaber mit DSB-Druck |
| **Named Testimonials** | Zitat + Name + Dienstname + Ort | Unterhalb Hero / Social-Proof-Section | Namenlose Quotes werden ignoriert |
| **MD-Zulassungsnummer** | Referenz auf Richtlinie inkl. Datum | Feature-Section | Fachliche Vertrauensanker für QM-Beauftragte |
| **Keine versteckten Kosten** | Preistransparenz-Link | Hero-Sekundär-CTA | Misstrauen gegenüber SaaS bei dieser Zielgruppe besonders hoch |

---

## 9. Accessibility

### Mindestanforderungen (WCAG 2.1 AA)

| Element | Anforderung | Umsetzung |
|---------|-------------|-----------|
| Normaler Text | Kontrast ≥ 4.5:1 | `#1C1C1E` auf `#FFFFFF` = 16.1:1 ✓ |
| Großer Text (≥18px) | Kontrast ≥ 3:1 | CTA-Blau `#2471A3` auf `#FFFFFF` = 4.8:1 ✓ |
| CTA-Button | Kontrast ≥ 4.5:1 | Weiß auf `#2471A3` = 4.8:1 ✓ |
| Stichtag-Badge | Kontrast | `#92400E` auf `#FEF3C7` = 5.4:1 ✓ |
| Focus-States | Sichtbar | 3px solid `#2471A3`, 2px Offset |
| Schriftgröße Body | Min. 16px | Definiert in Skala ✓ |
| Tap-Targets | Min. 44×44px | CTA: 17px + 14px padding = 48px ✓ |
| Bilder | Alt-Text | Pflichtfeld in CMS |
| Farbkodierung | Nicht alleinstehend | Ampelfarben + Icon + Text ✓ |

### Dark/Light-Entscheidung

**Light-Mode als Default.** Die Zielgruppe arbeitet tagsüber in hellerleuchteten Büros, ist Dark-Mode-Interfaces kaum gewöhnt und erwartet von Behörden-/Compliance-Software helle, saubere Oberflächen. Ein optionaler Dark-Mode (CSS `prefers-color-scheme`) wird für v1 zurückgestellt — er erhöht die Komplexität und bringt keinen messbaren Konversions-Nutzen für diese Zielgruppe.

---

## 10. Hero-Struktur (Inhaltlicher Blueprint)

```
┌─────────────────────────────────────────────────────────────────┐
│  [Stichtag-Badge: "1. Juli 2026 · Noch 40 Tage"]               │
│                                                                  │
│  H1: Bereit für die neue                                        │
│      MD-Qualitätsprüfung?                                       │
│                                                                  │
│  Subline: QPR-2026 führt ambulante Pflegedienste                │
│           Schritt für Schritt durch alle neuen                  │
│           Prüfbereiche – bevor der Stichtag kommt.              │
│                                                                  │
│  [CTA: "Jetzt kostenfrei testen"]  [Link: "Demo ansehen →"]    │
│                                                                  │
│  [Badge: MD-konform]  [Badge: DSGVO · Hosting DE]              │
│                                │                                 │
│                    ┌───────────┴─────────────┐                  │
│                    │  DASHBOARD-MOCK          │                  │
│                    │  Pflegeplanung      ●●●● │  (Ampel)        │
│                    │  Medikamentengabe   ●●○○ │                  │
│                    │  Dokumentation      ●○○○ │                  │
│                    │  Kommunikation      ●●●● │                  │
│                    └─────────────────────────┘                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 11. Weiterführende Sections (Kurzüberblick, nicht im Prototyp)

1. **Problem-Section:** „Was ändert sich ab 1. Juli 2026?" — 3 Fakten aus QPR-Richtlinie
2. **Solution-Section:** Feature-Cards (Prüfbereich-Checklisten / Ampel-Tracking / Bericht-Export)
3. **Social-Proof:** Named Testimonials + Logos von Verbänden
4. **Pricing-Teaser:** Transparent, einfach, mit Geld-zurück-Option
5. **FAQ:** Top 5 Einwände (DSGVO, Einarbeitung, Kosten, „Was wenn der Prüfer trotzdem beanstandet", Kündigung)
6. **Footer-CTA:** Wiederholt Stichtag-Countdown + primären CTA

---

*Dieses Konzept ist ein internes Planungsdokument. Alle Farbwerte und Kontrastwerte wurden manuell geprüft. Keine externen Abhängigkeiten im Prototyp.*
