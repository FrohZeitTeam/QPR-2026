# Programmierprojekt-Portfolio — R1/R2-Konzept umsetzungsreif

> Erarbeitet vom Agent-Team `qpr-r1r2` (8 Projekt-Owner) am 25.5.2026. Dies ist der **Einstieg fürs
> Dev-Team**: 8 einzeln auslieferbare Programmierprojekte (P1–P8), jedes mit eigener, detaillierter
> Spec (Datenmodell, Migrationen, Endpunkte, Akzeptanzkriterien, Tests, Aufwand, Wiederverwendung).
> Grundlage: [_konzept.md](../_konzept.md) + `docs/redesign-plan/` (AP0–AP7).

## Wichtig: vieles steht schon — das hier ist Erweiterung, kein Greenfield

Die Code-Verifikation aller Owner ergab übereinstimmend: **das R1/R2-Fundament ist bereits angelegt**
und das Team hat schon viel gebaut. Baseline (NICHT neu bauen):
- **Intake-Framework live** (Migration `0017`: `intake_questions/responses`, `org_facts`; Seed-Loader;
  `/api/intake/*`; `facts_service.build_facts/set_fact`; Frontend `IntakeBlock`+`MassnahmenPlan`).
- **`readiness_engine.py`-Skelett** (Signal-Skala, `qb_ampel`, `ItemReadiness`, `derive()`-Gerüst).
- **QB1–QB5-Intake-YAML für 1a UND 1b** liegen vor.
- **Bereits deployt** (aus früheren QM-Befunden/Ideen): #14 Fristen-Wächter/„heute alles grün",
  #18 QM-Prüfsiegel (`seal_service`), #19 Multi-Org/Berater, #23 4-stufige Ampel, #2/#3/#4 Scoring/nz-Gate/1b-Struktur, #22 WCAG-Ampel.

→ Die Projekte unten sind deshalb überwiegend **Härtung/Verdrahtung/Erweiterung**.

## Die 8 Projekte

| ID | Titel | Mappt auf | Abhängig von | Neue Migration? | Aufwand | Art |
|---|---|---|---|---|---|---|
| **P1** | [facts-Schicht & Schema](PROJEKT-P1-facts-schicht.md) | AP1 / R1 | — (Fundament) | 0019 (org_facts-Provenienz) | **M** ~4–6 PT | Erweiterung |
| **P2** | [Regel-Registry & `derive()`](PROJEKT-P2-regel-registry-engine.md) | AP2/3 / R1 | P1 | — (Logik) + `catalog_codes.py` | **L** ~6–8 PT | Verdrahtung |
| **P3** | [Fall-/Plausibilität](PROJEKT-P3-fall-plausibilitaet.md) | R2 | P1, P2 | ja (`care_cases`) | **L** | Neu (fachabnahme-gated) |
| **P4** | [Intake-Rollout/Härtung](PROJEKT-P4-intake-rollout.md) | AP4/5 | P2 | nein (Kernpfad) | **M** je QB | Härtung |
| **P5** | [Routine-/Digest-Fundament](PROJEKT-P5-routine-digest.md) | Alltag | P1 (teilw.) | ja (`digest_*`) | **M** | Erweiterung |
| **P6** | [Prüfungsmappe next-gen](PROJEKT-P6-pruefungsmappe-nextgen.md) | AP7 | AP0/P2 (a,b) | nur P6c | **a:S · b:M · c:L** | a/b Erweiterung |
| **P7** | [Daten-Import (CSV-MVP)](PROJEKT-P7-import.md) | R4 | P1 | ja (`import_jobs`) | **M** | Neu |
| **P8** | [KI-Fachgespräch-Simulator](PROJEKT-P8-fachgespraech-simulator.md) | R5 | P1, P3 | ja (`fachgespraech_*`) | **M–L** | Neu |

## Abhängigkeitsgraph

```
            ┌──────── P1 facts (Fundament) ────────┐
            │            │            │            │
            ▼            ▼            ▼            ▼
        P2 engine     P5 routine   P7 import   (P8 grounding)
            │
   ┌────────┼─────────┬──────────┐
   ▼        ▼         ▼          ▼
 P4 intake  P3 fall   P6a/P6b   (Mappe-Korrektheit)
            │
            ▼
          P8 fachgespräch (P1+P3)        P6c Web-Viewer (auf allem)
```

## Empfohlene Bau-Reihenfolge (Wellen)

- **Welle 1 — Fundament (blockiert alles):** **P1** + **P2**. Ohne die `facts`-Erweiterung und die
  Regel-Engine ist alles andere instabil. Hier zuerst die offenen AP0-Fachfixes mit reinziehen.
- **Welle 2 — Wert + Bindung (parallel):** **P4** (Intake-Härtung + Fachabnahme QB1–5), **P5** (Routine/
  Digest — füttert den Graphen + Retention), **P6a** (Vollständigkeits-Deckblatt, Quick-Win).
- **Welle 3:** **P3** (Plausibilität, *nach* Fachabnahme), **P6b** (Prüfer-Index Item→Beleg = Alleinstellung),
  **P7** (Import-MVP, senkt Doppeleingabe).
- **Welle 4 — später:** **P8** (Fachgespräch-Simulator), **P6c** (interaktive Web-Mappe), dann R6 Benchmark.

## Migrations-Sequenzierung (KOLLISION beachten!)

P1, P5, P7, P8 haben in ihren Specs jeweils `0019` angenommen — beim Bau **eindeutig vergeben**
(Head ist aktuell `0018`):

| Reihenfolge | Migration | Projekt |
|---|---|---|
| 1 | `0019` | P1 (org_facts-Provenienz) |
| 2 | `0020` | P5 (digest_subscriptions/log) |
| 3 | `0021` | P7 (import_jobs) |
| 4 | `0022` | P3 (care_cases) |
| 5 | `0023` | P8 (fachgespraech_sessions) |
| 6 | `0024` | P6c (Mappe-Handoff-Link) |
P2, P4, P6a, P6b: keine neue Migration.

## Querschnitt-Gates (verbindlich, von mehreren Owern unabhängig gefordert)

1. **`[FACHABNAHME]`** durch Fachexpert:in **vor** jedem inhaltlichen Scharfschalten (P3, P4) — haftungsrelevant.
2. **Falsch-grün-Invarianten** (P3 fixiert 5, P6 im Deckblatt): nie „bereit/grün" ohne belastbare Faktenbasis.
3. **PDF-QA-Gate** (`qm/pdf_qa`, D1–D11) als Pflicht-Gate vor Deploy bei allen Dokument-/Mappen-Änderungen (P6).
4. **Mensch-im-Loop** + kein Readiness-Rückschreiben + Pseudonymisierung (Art. 9 DSGVO) bei der KI-Schicht (P8).
5. **SQLite(Test)↔Postgres(Prod)**: Migrationen in CI gegen beide DBs; sqlite-bewusste CHECKs.

## Aufwands-Rollup (grob)
Welle 1 ≈ **L** (P1 M + P2 L). Welle 2 ≈ **L** (P4/P5 M + P6a S). Welle 3 ≈ **L** (P3 L + P6b M + P7 M).
Welle 4 ≈ **L** (P8 M–L + P6c L). → Gesamt mehrere Entwickler-Monate; aber jede Welle liefert eigenständigen,
deploybaren Wert (kein „Big Bang").

## Essenz fürs Dev-Team
> Startet mit **P1+P2** (Fundament, baut auf Migration 0017 + readiness_engine-Skelett auf), dann
> P4/P5/P6a parallel. Jede Spec ist eigenständig umsetzbar (eigene Akzeptanzkriterien + Tests). Migrations-
> nummern wie oben vergeben. Fachabnahme + PDF-QA-Gate sind nicht verhandelbar.
