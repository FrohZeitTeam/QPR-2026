# 10 — Master-Synthese: Großprojekt „Intelligentes vernetztes QM-System"

> Zusammenführung der 6 Fleet-Pläne (`01-architektur.md`, `qb1.md`–`qb5.md`, 3.354 Zeilen).
> Vision: `qpr-readiness-redesign-konzept.md`. Stand 2026-05-24.

## 1. Gesamtumfang
| Plan | Items (intake-Einheiten) | Kern |
|---|---|---|
| QB1 | 32 (1a 17 + 1b 15) | „offenkundige Risiken" statt klinischer Skalen; zentrale Risiko-Routine-Frage trägt Score |
| QB2 | 36 (1a 19 + 1b 17) | Leistungs-Relevanz (3-stufig); Kette Bedarf→Planung→Wirksamkeit |
| QB3 | 32 (24 1a + 8 neu AKI/pHKP) | Leistungs-Gating; HKP-RL Nr. 1–31; nur 1a |
| QB4 | 28 (14 + 14) | beobachtend/beratend, NIE „Lücke"; Schutz-Items getrennt |
| QB5 | 20 (1a≈1b) | dichteste Vernetzung (Mitarbeiter/Leitlinien/Doku); Nachweis-/Datum-Anker |
| **Σ** | **≈ 148 intake-Einheiten** | |

## 2. Architektur (aus 01-architektur.md, tragfähig & rückwärtskompatibel)
- **Additive Katalog-Tabellen:** `intake_questions` → `intake_options` (mit `signal ∈ {stark,teil,offen,nz}`) → `intake_option_actions` (`dokument:|prozess:|nachweis:`). Antworten tenant-scoped in `intake_responses`. Migrationen **0017–0020** (additiv, sqlite-bewusst; Head heute 0016).
- **Koexistenz:** Item mit ≥1 `intake_questions` = *migriert* (neuer Block, `intake_responses`); sonst Legacy (heutiges Rendering/Scoring). → kein Big-Bang-Risiko trotz „großem Wurf".
- **Profil-Speicher „facts":** Primärtabellen bleiben Quelle; `facts_service` projiziert eine flache `Facts`-Sicht; `org_facts` (key/value) für heimatlose/abgeleitete Fakten. Leistungsspektrum wird erste Klasse (`leistung.<key>`), `offers_aki/phkp` bleiben kompatibel.
- **Regelschicht (Registry-first):** deklarative `EDGES` (`fakt→frage|dokument|prozess|item-status`) + `INFERENCE_RULES`; die heute hartcodierte `staff_qualification_check` und der AKI/pHKP-Filter werden hierhin verallgemeinert (Referenz-Implementierungen).
- **Ableitungs-Engine:** reine `readiness_engine.derive()` (Nachfolger von `compute_scores`) → Item-Signal, Relevanz, „belegt", QB-Bereitschaft, **Maßnahmenplan**. Mappt Legacy-`status` auf die neue Signal-Skala → migrierte + Legacy-Items koexistieren in einem Assessment.
- **„belegt"-Kreis & Generierung:** der bestehende `generate_and_store`→`slot_key`/Evidence-Loop wird wiederverwendet (kein Neubau).
- **API additiv:** Katalog liefert `intake`+`prefill`; `PUT …/intake/{qid}`; `…/plan`. Generator/Evidence unverändert.
- **Frontend:** `IntakeBlock` rendert neutrale, fragenspezifische Optionen (keine Ampel an der Wahl); Ergebnis-Ansicht „Stärken + To-dos mit Ein-Klick-Vorlagen" statt Note.

## 3. Querschnitt-Befunde (von mehreren QB-Agenten unabhängig gemeldet)
1. **Taxonomie-/Mapping-Diskrepanz YAML ↔ Code-Maps** [QB2, QB3, QB5] — `item_template_map.py`, `staff_qualification_check.py`, `leitlinien_library.py` nutzen QB-Sub-Codes, die NICHT der amtlichen YAML-Taxonomie entsprechen (z. B. QB5.2=Hygiene im Code, AKI/pHKP unter QB3.2/3.3 im Code ohne YAML-Pendant, 1b teils unter QB3). → **Zentrales Arbeitspaket „Katalog-Code-Reconciliation"**, sonst greift die Auto-Befüllung/Gating ins Leere.
2. **`item_template_map`-Bugs** [QB1,2,4] — `_MAP_1B` QB2 verdrahtet Gewaltschutz/Meldeprotokoll statt Betreuungsplan/-verlauf; `_MAP_1A["QB2.5.3"]` = `hautbefund_verlaufsbogen` (falsch); QB4 4.2.4/4.3.*/4.4.* ungemappt; QB1.1.4 → `einwilligungsdokument` fehlt. → Bugfix-Liste.
3. **`_derive_bewertungstyp` lässt QB4/1b auf `ABCD` durchfallen** [QB4] → würde 1b fälschlich benoten. + **freitext-`offen` wird in `build_gaps` fälschlich als Lücke geführt** [QB4]. → Engine-Fixes; **QB4 darf nie als Lücke zählen** (web-fachlich bestätigt: QB4 ist nicht A/B/C/D, nur beschreibend/beratend).
4. **Signal-Stränge trennen** [QB4, deckt sich mit Auditor-Befund R3/Osei] — Ergebnisqualität (QB1–QB3) vs. Schutz (QB4) vs. QM/Hygiene (QB5) → getrennte Bereitschafts-Ampeln statt einer gemischten Note; D-Befund als K.O. hervorheben.
5. **Leistungs-Relevanz = universeller Hochwert-Hebel** [QB2, QB3] — 3-stufig (Aspekt/Item/Fall); Grundpflege-Dienste sehen keine irrelevanten Items/Fehl-Ampeln mehr.
6. **Vernetzungs-Dichte QB5** [QB5] — 8 Items auto aus Mitarbeiterstamm, Leitlinien-Bibliothek-Kopplung, QM-Handbuch als Klammer.

## 4. Fachliche Korrektheits-Befunde (unser Katalog hat echte Fehler — teils SOFORT fixbar)
- **QB1:** Seed fordert fälschlich STRATIFY/Braden/MNA/BESD; amtlich nur 3 Aspekte (1.1 Aufnahme, 1.2 Risiken, 1.3 Destabilisierung), Risiken **ohne gesonderte Assessmentschritte**; **1b-§53b-Kräfte dürfen keine Skalen**. [Quelle: MD-Bund QPR 1a 19.05.2025 / 1b 05.12.2025]
- **QB5:** Hygieneplan **jährlich** (nicht „2 Jahre" wie in Wissensbasis) + jährliche Hygienebelehrung; §71-Leitung 460 UE + 2 J. in 8-J.-Rahmenfrist (heutiger `_years_since` misst nur Betriebszugehörigkeit); §53b-Betreuungskräfte (1b) 160 UE + **16 UE/Jahr**.
- **QB4:** Rechtsanker **§ 1831 BGB** (Betreuungsrechtsreform 2023, ersetzt § 1906) — im Template bereits korrekt.
- **QB3:** HKP-RL-Leistungsverzeichnis Nr. 1–31 korrekt; AKI § 37c SGB V mit Pflicht-Potenzialerhebung (Muster 62A, 2-Jahres-Ausnahme).

## 5. Neue Vorlagen (aggregiert, priorisiert)
- **Hoch:** `aktivierungsnachweis`, `meldung_pflegedienst_arzt_1b` [QB2].
- **Mittel:** Lagerungs-/Bewegungsplan, Katheter-/Stoma-Versorgungsprotokoll [QB3]; `hygiene_begehungsprotokoll` (1a-Variante) [QB5]; `konflikt_deeskalation_leitfaden` + Schutzkonzept-Baustein „sexualisierte Gewalt" [QB4]; 6 QB2-mittel.
- **Niedrig/optional:** ~10 (Injektions-/Insulin-/Geräte-/pHKP-Verlaufsbögen, Erstgesprächs-/Beobachtungsblätter, Audit-/QZ-Protokoll). → Großteil ist durch existierende REGISTRY-Vorlagen gedeckt.

## 6. Roadmap / Arbeitspakete
- **AP0 — Sofort-Wert (klein, unabhängig vom Engine-Umbau, geringes Risiko):** fachliche Katalog-Korrekturen (QB1-Skalen raus, QB5-Intervalle, §-Anker) + `item_template_map`-Bugfixes + `_derive_bewertungstyp`-Fix (1b nie ABCD) + freitext-`offen` nicht als Gap. → verbessert das HEUTIGE Produkt sofort.
- **AP1–AP3 — Engine/Schema:** intake-Tabellen + `facts_service` + Regel-Registry + `readiness_engine.derive()`; Migrationen 0017–0020; Katalog-Code-Reconciliation (Querschnitt-Befund 1).
- **AP4 — QB1 als Referenz:** intake-YAML + `IntakeBlock`-Rendering + Maßnahmenplan-Ansicht; mit Test-Personas validieren.
- **AP5 — Rollout QB2–QB5** (intake-YAML je QB).
- **AP6 — Vernetzung scharf:** Leistungs-Relevanz 3-stufig, Mitarbeiter→Qualifikation, Leitlinien, Ereignis→„belegt".
- **AP7 — Output-Redesign:** „Stärken + Maßnahmenplan mit Ein-Klick-Vorlagen".

## 7. Experten-Review-Liste (für fachliche Endabnahme; je QB ~5 Flags in den Detaildateien)
Kernpunkte: QB1-Skalen-Streichung & „offenkundig ohne Assessment" (hohe Tragweite); QB4 Score-Neutralität + Schutz-Strang; QB3 AKI-Potenzialerhebung & Leistungs-Gating-Grenzen; QB5 Fortbildungs-Fristen (§71/§53b) & Hygiene-Intervall; QB2 Grundpflege↔Behandlungspflege-Abgrenzung. → **Optional: dedizierter Experten-Review-Agent** über die konsolidierten Pläne, bevor Inhalte scharf gehen.

## 9. Korrekturen nach Code-Verifikation & Experten-Review (2026-05-24)
- **Aktive 1b-Struktur ist QB1/QB2/QB3** (`qpr_2026_teil_1b_2026_2.yaml`), **nicht** QB1/2/4/5 — letzteres ist die **inaktive** 2026.1-Datei und hat mehrere Agenten-/Planungs-Annahmen verfälscht. Aktiv: **1b QB3 = „Einrichtungsbezogene Qualitätsaspekte: QM & Hygiene" (binär)**. → Die QB4/QB5-Inhalte für 1b gehören an **1b QB3 (QM/Hygiene)** bzw. entfallen; „QB3 nur 1a" gilt für ärztl. Maßnahmen, aber 1b hat ein eigenes QB3 (QM). Frontend `lib/qb-labels.ts` 1b auf QB1/2/3 **korrigiert** (war live falsch — QB3 fiel auf 1a „Ärztlich verordnete Behandlung" zurück). `_derive_bewertungstyp` 1b war bereits korrekt (QB1 ABCD / QB2 freitext / QB3 binär) → mein Zwischenfix + Migration 0017 wieder **zurückgenommen**.
- **AKI-Potenzialerhebung korrigiert:** 6-Monats-Regelintervall (Muster 62A), jährlich nur bei Negativbefund, Verzicht erst nach 2× negativ über ≥ 2 J. — **nicht** „2-Jahres-Ausnahme" (in §4 oben + `qb3.md` zu korrigieren). [Experten-Review]
- **Experten-Review** (`20-experten-review.md`): **5/6 GO**, 1 Sach-Änderung (AKI-Intervall). Bestätigt: QB1-Skalen raus (aber Seed-help_text noch falsch → vor Rollout fixen), QB4 nicht benotet, QB5 binär, §71-Check misst fälschlich Betriebszugehörigkeit statt 8-J.-Rahmenfrist, Mapping-Bugs (1b-QB2→Gewaltschutz) fachlich falsch, Signal-Stränge GO. + 9 KLÄREN-Punkte für menschliche Fachabnahme (Primärquellen gegenlesen; 1b-Fassungsdatum 05.12.2025 vs. 2021-05 widersprüchlich).

## 8. Empfehlung
**AP0 sofort starten** (fachliche Korrekturen + Bugfixes — verbessern das Live-Produkt unmittelbar, kein Schema-Risiko), **parallel AP1 (Engine/Schema) beginnen**. Inhalts-Rollout (AP4/5) baut auf den 5 QB-Detailplänen auf. Vor dem Inhalts-Scharfschalten: Experten-Review-Pass.
