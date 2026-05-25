# Konzept zur Systemverbesserung — Lead-Synthese (Team qpr-konzept)

> Erarbeitet von einem Agent-Team (3 Teammates) am 25.5.2026. Lead-Konsolidierung der drei
> Detail-Reports: [Alltags-Anwendungsfelder](alltag-anwendungsfelder.md) ·
> [Bessere Prüfungsmappe](bessere-pruefungsmappe.md) · [Forschungsrichtungen](forschungsrichtungen.md).

## Die Kernentscheidung (Antwort auf „welche Richtung?")

**„Mehr Alltag" vs. „bessere Mappe" ist die falsche Frage.** Beide sind nur **Ausgabekanäle
derselben Engine**. Der Marktscan macht das eindeutig:
- Das **System-of-Record gehört den Incumbents** (MEDIFOX DAN, Vivendi) — gegen deren Doku zu
  konkurrieren ist verloren. Unser Platz ist die **Schicht darüber: Prüfungs-/QM-Intelligenz**.
- Die **QPR ab 1.7.2026 prüft Plausibilität am Fall** (9-Personen-Stichprobe, Fachgespräch,
  Inaugenscheinnahme) — *nicht* Dokumenten-Vollständigkeit. Eine „vollständige Mappe" allein
  besteht diese Prüfung nicht mehr.
- **Single-Org deckelt** die drei besten Marktsegmente (Berater/Verbund/Träger).

**→ Forschungsrichtung: nicht Alltag *oder* Mappe, sondern das gemeinsame Fundament —
R1 (vernetzter Daten-Graph „Fakt→Frage→Dokument→Nachweis→Status") + R2 (Fall-/Plausibilitäts-
Intelligenz). „Alltag" wird priorisiert, weil er den Graphen *füllt*; „Mappe" wird zur *Vitrine*
dieses Moats, nicht zum eigenständigen Schwerpunkt.**

## Priorisierung (die Wette)

| Rang | Richtung | Warum |
|---|---|---|
| **1 jetzt** | AP0-Fachfixes + **R1 Daten-Engine-Kern** (`facts_service`, Regel-Registry, `derive()`) | Fundament; AP0 verbessert sofort das Live-Produkt, R1 macht alles andere billiger |
| **2 jetzt parallel** | **R2 Fall-/Plausibilitäts-Intelligenz** | direkteste Antwort auf den QPR-2026-Paradigmenwechsel; das fachliche Alleinstellungsmerkmal |
| **3 Quick-Win** | **Alltags-Inkremente, die R1 füttern** + Leichte Sprache/Glossar | Bindung + Faktenzufluss bei kleinem Aufwand |
| **4 LOI-gated** | **R3 Multi-Org** | größter Markthebel, aber erst nach Pilot-LOI bauen |
| **5 Komplement** | **R4 Import** aus Doku-Systemen (CSV-MVP) | senkt Doppeleingabe, macht uns zum Komplement statt Konkurrent |
| **6 später** | **R5 KI** (Fachgespräch-Simulator zuerst), dann **R6 Benchmark** | KI erst auf belastbarer Faktenbasis; Benchmark erst ab kritischer Masse |

## Die konkrete Bau-Ebene (Top 3 je Kanal)

**Alltag** (Motor, der den Graphen füllt — Infrastruktur zu ~70 % vorhanden):
1. **Wöchentlicher QM-Push** aus `cockpit_service.today_overview` (S) — höchster Hebel, trägt die anderen.
2. **Fortbildungs-/Pflichtschulungs-Wächter** aus `training_history` (M) — stärkster Daueralltagswert.
3. **Ereignis-Routine + Maßnahmen-Tracking** (M) — höchste Frequenz, erzeugt Pflicht-Bericht.
→ Gemeinsamer Nenner: **ein „Routine-/Digest"-Fundament** (Cron + E-Mail-Digest) trägt alle drei.

**Mappe** (Vitrine des Moats — schon mehr als ein PDF, mit Bookmarks/Coverage im Backend):
1. **Vollständigkeits-Deckblatt** aus `compute_coverage` (S) — größter Sprung, Garantie statt Hoffnung.
2. **Prüfer-Index Item→Beleg** via vorhandener `item_codes` (M) — stärkstes Alleinstellungsmerkmal.
3. **Interaktive Web-Mappe / Prüftag-Viewer** (L) — der Schritt über das statische PDF hinaus.
→ Voller Wert erst, wenn die Mappe aus R1/R2 **lebende personenbezogene Nachweise** zieht.

## 12-Monats-Forschungs-Roadmap (Skizze)
- **Q1 (Jun–Aug 2026, vor dem 1.7.!):** AP0-Fachfixes + R1-Engine-Kern (QB1 als Referenz); Experten-
  Klärpunkte schließen; 3–5 Berater/Verbünde für R3-Pilot-LOI ansprechen.
- **Q2:** R2 Fall-/Plausibilitäts-Modul; Alltags-Inkremente mit Faktenzufluss + Leichte Sprache; QB2–5-Rollout.
- **Q3:** Vernetzung scharf (AP6); R3 Multi-Org *falls LOI*; Output-Redesign = die neue Mappe als Vitrine (AP7).
- **Q4:** KI-Schicht v1 (Fachgespräch-Simulator zuerst, RAG auf R1-Fakten, Mensch-im-Loop); R6-Vorstudie.
Details: [forschungsrichtungen.md §3](forschungsrichtungen.md).

## Bewusst NICHT (jetzt)
Eigene Voll-Pflegedokumentation (Frontalkampf vs. Incumbents) · Mappe als isolierter Schwerpunkt
(ohne R1/R2 nur ein Ordner, den die neue QPR nicht mehr belohnt) · Multi-Org spekulativ ohne LOI ·
Benchmark vor kritischer Masse.

## Essenz
> Forsche am **Fundament, nicht am Ausgabekanal**: ein vernetzter Daten-Graph (R1) + Fall-Plausibilität
> (R2). Der Alltag füllt ihn, die Mappe zeigt ihn. Das ist zugleich der einzige Moat gegen Incumbents
> und die einzige echte Antwort auf die plausibilitätsgetriebene Prüfung ab 1.7.2026.
