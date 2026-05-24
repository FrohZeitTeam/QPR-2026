# WCAG 2.1 AA – Barrierefreiheits-Audit QPR-2026 Web-App

**Geprüft:** statische Code-Analyse von `apps/web/` (Next.js App Router, TS, Tailwind v4)
**Datum:** 2026-05-24
**Zielgruppe:** u. a. ältere Inhaber/QMB – erhöhte Anforderungen an Kontrast, Schriftgröße, klare Statusvermittlung
**Methode:** keine Browser-Ausführung; Kontrast-Ratios rechnerisch (sRGB-Relativ­luminanz nach WCAG 2.x).

---

## Ampel-Übersicht (Verstöße je WCAG-Prinzip)

| Prinzip | AA-Verstöße | A-Verstöße | Bewertung |
|---|---|---|---|
| 1. Wahrnehmbar (Perceivable) | 5 | 0 | 🔴 |
| 2. Bedienbar (Operable) | 0 | 0 | 🟢 |
| 3. Verständlich (Understandable) | 1 | 0 | 🟡 |
| 4. Robust | 0 | 1 | 🟡 |

**Gesamt:** 6 AA-Verstöße, 1 A-Verstoß. Schwerpunkt klar bei **Kontrast (1.4.3)**.
Positiv: Tastatur-Bedienbarkeit, Fokus-Sichtbarkeit, Landmarks, Formular-Labels, Skip-Link und der mobile Readiness-Wizard sind solide umgesetzt (Befund #5 aus Runde 5 ist behoben).

---

## 1. Kontrast (WCAG 1.4.3 / 1.4.11)

> Berechnete Ratios. Schwelle: Normaltext ≥ 4.5:1, Großtext/UI-Komponenten ≥ 3:1.

### 🔴 BEFUND K1 – Ampel-Komponente nutzt NICHT die korrigierten Farbwerte (AA-Verstoß, 1.4.3 / 1.4.11)
**Datei:** `components/ui/Ampel.tsx:11-34, 94-110`
Die `globals.css` definiert WCAG-konforme Ampel-Variablen (`--color-ampel-gruen #1e7040` = 6.09:1, `--color-ampel-gelb #8a5a12` = 5.91:1). Die zentrale Ampel-Komponente verwendet diese aber **nicht** – sie hat eigene, hartkodierte Hex-Werte:

- `dotClass: "bg-[#2E8B57]"` (grün) auf Weiß = **4.25:1** → bei `AmpelScore` als großer Score-Text (`text-[#2E8B57]` auf `bg-green-100`) nur **3.87:1** → FAIL für Normaltext.
- `dotClass: "bg-[#C6892A]"` (gelb) auf Weiß = **2.99:1**; als Score-Text auf `bg-yellow-100` = **2.79:1** → FAIL sogar für Großtext und für UI-Komponenten (1.4.11).
- `border-[#2E8B57]` / `border-[#C6892A]` (Score-Ring, Zeile 94-101): grafische Begrenzung < 3:1 → 1.4.11-Verstoß.

Diese Werte sind exakt die in Runde 5 als fehlerhaft markierten (`gruen 4.25`, `gelb 2.99`) – der Fix wurde in `globals.css` gemacht, aber `Ampel.tsx` greift nicht darauf zu.

**Fix:** In `Ampel.tsx` die hartkodierten `#2E8B57`/`#C6892A` durch die CSS-Variablen ersetzen: `bg-ampel-gruen`/`bg-ampel-gelb`/`bg-ampel-rot` bzw. `text-ampel-*`, `border-ampel-*`. Damit erbt die Komponente automatisch die geprüften 6:1-Werte. Score-Text zusätzlich auf weißem statt eingefärbtem Grund prüfen.

### 🔴 BEFUND K2 – Slot-Status-Punkte/Doctype-Ampel nutzen dieselben Fehlfarben (AA-Verstoß, 1.4.11)
**Datei:** `lib/slot-labels.ts:21,26,31` (genutzt in `SlotCard.tsx:60-64`, `SlotMatrix`)
`dotClass: "bg-[#2E8B57]"` (4.25:1), `"bg-[#C6892A]"` (2.99:1), `"bg-[#2E86C1]"` (petrol-500, 3.97:1 auf Weiß). Diese farbigen Status-Punkte sind bedeutungstragende UI-Komponenten und unterschreiten 3:1.
**Fix:** Punkte auf die `ampel-*`-Variablen umstellen (grün `#1e7040`, gelb `#8a5a12`); für „Eigendokument“ statt `#2E86C1` das dunklere `cta #1a5276` (8.36:1) verwenden.

### 🔴 BEFUND K3 – Sidebar-Sekundärtext `petrol-300` auf `petrol-600` (AA-Verstoß, 1.4.3)
**Datei:** `components/AppSidebar.tsx:171` (`text-petrol-300` E-Mail-Zeile)
`petrol-300 #72a5cf` auf `petrol-600 #1a5276` = **3.18:1** → FAIL für Normaltext (E-Mail-Adresse, klein gesetzt). `petrol-200` (4.53:1, Zeile 168/125) ist grenzwertig ok, `petrol-100` (6.25:1) wäre sicher.
**Fix:** Sekundärtext in der Sidebar auf `text-petrol-100` anheben.

### 🔴 BEFUND K4 – `text-gray-400` als lesbarer Text (AA-Verstoß, 1.4.3)
**Dateien (Auswahl):**
- `readiness/page.tsx:208` Hinweistext „Es läuft bereits ein Check …“ (`text-gray-400`)
- `dashboard/page.tsx:144` „Noch nicht bewertet“; `100,104` Datumszeilen
- `readiness/[id]/page.tsx:374,621` ; `bestandsaufnahme/page.tsx:353`
- `SlotCard.tsx:77,85,121,125` (Itembezug, „bis …“, „Entwurf-Vorlage“), `DocRow.tsx:248`
- `components/ui/Feedback.tsx:62` EmptyState-Description verwendet `text-gray-500` (ok) – aber Icon `text-gray-400` (dekorativ, ok).

`gray-400 #9ca3af` auf Weiß = **2.54:1** → klarer FAIL. Betrifft echten Informationstext, nicht nur Deko. Besonders relevant für die ältere Zielgruppe.
**Fix:** Für informationstragenden Text mindestens `text-gray-500` (4.83:1) verwenden; `gray-400` nur für rein dekorative Icons/Trennelemente. Hinweistexte wie der „läuft bereits ein Check“-Block auf `text-gray-600`/`gray-700` anheben.

### 🔴 BEFUND K5 – Deaktivierte „gesperrt“-Badges `gray-400` auf `gray-100` (AA-Verstoß, 1.4.3)
**Datei:** `DocRow.tsx:314,355,336` und `SlotCard.tsx:77` (optional-Badge)
`gray-400 #9ca3af` auf `gray-100 #f3f4f6` = **2.31:1** → FAIL. Die „Word (.docx)“- und „Weitere Formate“-Schloss-Badges sowie das „optional“-Label tragen Bedeutung (Feature gesperrt / Pflichtstatus) und sind kein reiner Disabled-Deko-Zustand.
**Fix:** Für die Labels mindestens `text-gray-600` auf `gray-100` (6.87:1). Reiner deaktivierter Zustand zusätzlich über Icon (Schloss ist vorhanden) – Farbe darf nicht alleiniger Träger sein.

> **Bestanden (kein Befund):** `green-800/700`, `yellow-800/700`, `red-800` auf den jeweiligen `-100`-Tönen (4.57–6.8:1); `amber-700/800` auf `amber-50`; `rose-800` auf `rose-50`; `blue-800` auf `blue-100`; `cta #1a5276` (8.36:1), `petrol-700` (10.87:1), `gray-500/600`. Die `SIGNAL_UI`/`AMPEL_UI`-Chips (`lib/intake.ts`) und `Badge.tsx`/`Feedback.tsx`-Alert-Tönungen sind kontrastkonform.

---

## 2. Tastatur-Bedienbarkeit (WCAG 2.1.1, 2.4.7) — 🟢 keine Verstöße

- Alle interaktiven Elemente sind echte `<button type="button">`/`<a>`/`<Link>` – **keine klickbaren `<div>` ohne Rolle** gefunden (geprüft: QbTabs, StatusSelector, IntakeBlock/IntakeQuestionRow, SlotCard, SlotMatrix, DocRow, Dashboard-Cards, Onboarding).
- Fokus-Sichtbarkeit durchgängig: globaler `:focus-visible`-Ring in `globals.css:45-48` plus komponentenweite `focus-visible:ring-2 focus-visible:ring-cta`. `focus:outline-none` ist überall mit `focus-visible:ring-*` kombiniert – korrekt.
- Touch-/Klickziele: Buttons mit `min-h-[44px]` (Button.lg, QbTabs horizontal, StatusSelector, Sidebar-Nav, Topbar-Hamburger) – gut für Zielgruppe und WCAG 2.5.5 (AAA, freiwillig erfüllt).
- Mobile-Drawer (`AppSidebar.tsx:91-115`): Escape schließt, Fokus wird beim Öffnen gesetzt, Schließen bei Routenwechsel. **Hinweis (kein AA-Verstoß):** Fokus-Trap ist nur „erstes Element fokussieren“, kein echter zyklischer Trap; Tab kann hinter den geöffneten Drawer wandern. Empfehlung: vollständigen Focus-Trap + `inert`/`aria-hidden` auf dem Hintergrund-Content ergänzen.

---

## 3. Semantik / ARIA (WCAG 1.3.1, 2.4.6, 4.1.2)

### 🟡 BEFUND S1 – Custom Radio/Checkbox-Gruppen ohne Tastatur-Pfeilnavigation (A-Grenzfall, 4.1.2)
**Datei:** `components/readiness/IntakeBlock.tsx:286-319`
Optionen sind `<button role="radio"|"checkbox" aria-checked>` im `role="radiogroup"`/`role="group"`. ARIA-Rollen und -States sind korrekt gesetzt. Bei einer ARIA-Radiogroup erwartet der Nutzer aber Pfeiltasten-Navigation und Roving-Tabindex; hier ist jede Option separat per Tab erreichbar und nur per Enter/Space wählbar. Das ist **bedienbar** (kein A-Blocker), entspricht aber nicht dem erwarteten ARIA-Pattern.
**Fix (empfohlen, niedrige Priorität):** Entweder native `<input type="radio">`/`<input type="checkbox">` mit gestyltem Label nutzen, oder Roving-Tabindex + Pfeiltasten-Handler ergänzen. Native Inputs sind für die ältere Zielgruppe ohnehin robuster.

### Positiv (kein Befund)
- **Überschriften-Hierarchie:** Seiten haben genau ein `<h1>` (Dashboard, Onboarding, Readiness-Detail, Bestandsaufnahme), Sektionen `<h2>`/`<h3>`. Konsistent.
- **Formular-Labels:** `Field.tsx` koppelt `<label htmlFor>` mit `useId()`-generierter `id`, setzt `aria-invalid` bei Fehlern, `required *` zusätzlich textuell. Onboarding-Radios in `<label>` eingebettet. Vorbildlich.
- **Landmarks:** `<html lang="de">` (`layout.tsx:24`), `<main id="main-content">`, `<header>`, `<nav aria-label>`, `<aside>`, `<section aria-labelledby>`. Skip-Link „Zum Hauptinhalt springen“ vorhanden (`(app)/layout.tsx:53-59`) → WCAG 2.4.1 erfüllt.
- **Icons:** dekorative SVGs konsequent `aria-hidden`; Icon-only-Buttons haben `aria-label` (Topbar Logout/Hamburger, DocRow Bearbeiten/Löschen, Sidebar schließen). Emoji-QB-Icons mit `aria-hidden`.
- **Alert:** `role="alert"` (error) / `role="status"` (info) korrekt (`Feedback.tsx:27`).
- **Keine `<img>` ohne Alt** im geprüften Code (Logo per Text-Wortmarke, sonst SVG).

---

## 4. Mobile / Responsive (WCAG 1.4.10 Reflow) — 🟢 Befund #5 behoben

- **Readiness-Wizard QB-Navigation:** Der in Runde 5 gemeldete Bruch (QB3–5 hinter dem Viewport) ist behoben. Zwei Mechanismen:
  - `readiness/[id]/page.tsx:510-528`: horizontale, scrollbare Tab-Leiste (`lg:hidden`), `QbTabs variant="horizontal"` mit `overflow-x-auto`, rechtem Fade-Gradient als sichtbarer Scroll-Hinweis und Text „← wischen →“.
  - `bestandsaufnahme/page.tsx:329-358`: QB-Navigation als `flex flex-wrap` (umbricht statt zu überlaufen) in sticky Header.
- **Layout:** durchgehend `flex flex-col lg:flex-row`, `grid-cols-1 sm:grid-cols-2/3`, `min-w-0` + `truncate` gegen Overflow. Sidebar wird unter `lg` zum Off-Canvas-Drawer.
- **Dokumententabelle:** `dokumente/page.tsx:488` `overflow-x-auto` um die `<table>` – auf Schmal-Viewport horizontal scrollbar (akzeptabel; eine Card-Ansicht wäre für die Zielgruppe komfortabler, aber kein AA-Verstoß).
- Keine festen `width`-Pixelwerte gefunden, die Reflow brechen (nur `max-w-*`, `min-w-[...]` an Selects mit Container-Scroll).

**Kein AA-Verstoß.** Optionaler Hinweis: Der horizontale Scroll-Streifen verlässt sich auf Wischen/Trackpad; Tastatur-Nutzer erreichen QB-Buttons per Tab (ok), aber eine umbrechende `flex-wrap`-Variante wie in der Bestandsaufnahme wäre auch hier nutzerfreundlicher und konsistenter.

---

## 5. Statusvermittlung nicht nur über Farbe (WCAG 1.4.1) — 🟢 keine Verstöße

Durchgängig Mehrkanal-Kodierung (Farbe + Text + Form/Icon):
- **Ampel-Badge** (`Ampel.tsx:71-74`): farbiger Punkt **plus** Textlabel („Gut“ / „Verbesserungsbedarf“ / „Handlungsbedarf“ / „Nicht bewertet“) **plus** Prozentwert.
- **QB-Tabs / Dashboard-Cards:** Verteilungs-Chips mit Zähltext (`3× A`), `worst`-Markierung zusätzlich per `ring-current` (Form, nicht nur Farbe), QB-Note als Buchstabe A–D.
- **Intake-Signale** (`intake.ts:122-146`): Punkt + Textlabel („Gut aufgestellt“/„Im Aufbau“/„Wir unterstützen Sie“).
- **Slot-/Dokumentstatus** (`slot-labels.ts`): Badge **mit Text** („Freigegeben“, „Läuft ab“, „Abgelaufen“); Status-Punkt zusätzlich mit `aria-label`/`title` (`SlotCard.tsx:62-63`).
- **Vollständigkeits-Häkchen** in Bestandsaufnahme als ✓-Icon statt nur Farbe.

Die Farbwahl ist redundant – Befund #5-Risiko (Ampel nur farbig) besteht inhaltlich nicht; der verbleibende Mangel ist rein der **Kontrast** der Farben selbst (siehe K1/K2).

---

## Priorisierte Maßnahmenliste

| Prio | Befund | Aufwand | Wirkung |
|---|---|---|---|
| 1 | K1 – `Ampel.tsx` auf `ampel-*`-CSS-Vars umstellen | gering (Suchen/Ersetzen) | hoch – zentrale Komponente |
| 1 | K2 – `slot-labels.ts` Punktfarben auf `ampel-*`/`cta` | gering | hoch |
| 2 | K4 – informationstragenden `text-gray-400` → `gray-500/600` | mittel (mehrere Stellen) | hoch (Zielgruppe) |
| 2 | K5 – gesperrte/optionale Badges `gray-400` → `gray-600` | gering | mittel |
| 3 | K3 – Sidebar `text-petrol-300` → `petrol-100` | gering | mittel |
| 4 | S1 – Intake-Optionen auf native Inputs/Roving-Tabindex | mittel | niedrig (nur Pattern-Konformität) |
| 4 | Voller Focus-Trap im Mobile-Drawer | mittel | niedrig |

**Kernbotschaft:** Struktur, Tastaturbedienung, Labels, Landmarks und der Mobile-Wizard sind in gutem Zustand. Der einzige systematische AA-Block ist **Kontrast** – und der Großteil davon ist eine Ein-Datei-Korrektur (`Ampel.tsx` + `slot-labels.ts` greifen die bereits korrekt definierten WCAG-Variablen nicht ab).
