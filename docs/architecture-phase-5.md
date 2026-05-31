# Architektur-Doku Phase 5 — QM-Cockpit-Rebuild

**Stand:** 2026-05-31 (Atlas-Sprint abgeschlossen, Issue #283).

## Übersicht

Phase 5 ist die Transformation von QPR-2026 (MD-Readiness-Tool) zum QM-Cockpit
(breite Compliance-Plattform). Dieses Dokument beschreibt das Architektur-Bild
nach Abschluss der Backend-Foundation und der Cockpit-UI.

## Datenfluss: Onboarding bis Status

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          USER (Inhaber / QMB)                              │
└──────────────┬────────────────────────────────────┬──────────────────────┘
               │ 1) Onboarding                        │ 5) Override
               ▼                                      ▼
┌─────────────────────────────┐         ┌─────────────────────────────────┐
│  ProfilWizard (6 Schritte)  │         │  PflichtDetail (Drawer)         │
│  /onboarding/profil         │         │  - Quelle, Cross-Refs, Sanktion │
│  - 37 Felder                │         │  - Inferenz-Begründung          │
│  - debounced Auto-Save      │         │  - Override-Form                │
└──────────┬──────────────────┘         │  - History-Liste                │
           │ PUT /api/cockpit/atlas/profil    └──────────┬──────────────────┘
           ▼                                              │ POST /api/cockpit/atlas/status
┌─────────────────────────────────────────┐               ▼
│  profil_wizard_service                  │     ┌─────────────────────────────┐
│  - Atomarität: validate then write      │     │  status_repo.override()     │
│  - jeder Pfad als OrgFact 'atlas.<feld>' │     │  - ueberschrieben_durch     │
│  - Audit-Log 'profil.update'             │     │  - History (Append-Only)    │
└──────────┬──────────────────────────────┘     └─────────────────────────────┘
           │                                              ▲
           │ 2) Inferenz triggern                         │ ueberschrieben_durch IS NOT NULL
           ▼                                              │ schützt vor bulk_upsert
┌─────────────────────────────────────────┐              │
│  POST /inferenz-run                     │              │
│  → AtlasFilter (N1)                     │              │
│  → InferenceEngine.evaluate (N2)        │              │
│  → status_repo.bulk_upsert              │──────────────┘
└──────────┬──────────────────────────────┘
           │ 3) Dashboard laden
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  PflichtenDashboard                                                     │
│  - BenchmarkWidget (Score + Branchen-Median + Mock-Disclaimer)         │
│  - Drip-Default (Tier-A; Tier-B nach Tag 7)                            │
│  - "Alles zeigen"-Toggle + Pin-Funktion (Multi-Mandant via orgKey)     │
│  - Versteckt-Banner ("N weitere Pflichten ausgeblendet")               │
│  - Filter Kategorie/Status + Layout Karten/Liste                       │
└─────────────────────────────────────────────────────────────────────────┘
```

## Drei Datenquellen, klare Trennung

```
┌───────────────────────────────────┐
│  qm-research (privates Repo)      │   ◄── Domain-Wissen, read-only
│  - pflichten/*.yaml (221)          │       (Snapshot in apps/backend/atlas/)
│  - scope/profil-vocabulary.yaml   │
│  - scope/inventar.yaml (Tier)     │
└─────────────┬─────────────────────┘
              │ sync_atlas.sh
              ▼
┌───────────────────────────────────┐
│  apps/backend/atlas/              │   ◄── Snapshot in Produkt-Repo
│  - VERSION (qm-research-Commit)   │       gepinned auf Atlas-Stand
└─────────────┬─────────────────────┘
              │ Boot: load_atlas() → app.state.atlas_repo
              ▼
┌───────────────────────────────────┐
│  Produkt-DB                       │   ◄── Org-spezifischer State
│  - organizations                  │
│  - org_facts (Profil-Antworten)   │
│  - org_pflicht_status (Status)    │
│  - org_pflicht_status_history     │
└───────────────────────────────────┘
```

**Wichtig:** Pflicht-Inhalte gibt's NICHT in der Produkt-DB. Eine Pflicht ist
identifiziert durch ihre `pflicht_id` (String, kein FK), und der Inhalt kommt
beim Request aus dem Atlas-Mount.

## Atlas-Filter-Engine (N1)

Eingabe: `OrgProfil` (37 Felder), Atlas-Pflichten.

Pro Pflicht prüft `AtlasFilter.matches()` den `geltungsbereich`-Block:
- `rechtsform`: leer oder `[alle]` → match-all, sonst Schnittmenge
- `groesse.min_beschaeftigte` / `max_beschaeftigte` / `min_patienten`: numerischer Bereich
- `branche`: Schnittmenge muss nicht-leer sein
- `bundesland`: `"alle"` oder Schnittmenge
- `leistung`: Schnittmenge wenn gesetzt

Bei unvollständigem Profil (Feld fehlt): Pflicht wird inkludiert + mit
`profil_unvollstaendig=True` markiert. **Kein Silent-Drop.**

Performance: 207 Master-Pflichten in <50ms (in-memory, kein DB-Trip).

## Inferenz-Engine (N2)

Eingabe: Pflicht (mit `inferenz`-Block), `OrgProfil`.

```yaml
inferenz:
  - wenn:
      groesse.min_beschaeftigte: { gte: 21 }
    dann:
      status_vorschlag: erforderlich
      begruendung: "Ab 21 Beschäftigten greift DGUV V1 §20 Sicherheitsbeauftragten-Pflicht"
  - wenn:
      groesse.max_beschaeftigte: { lte: 20 }
    dann:
      status_vorschlag: nicht-erforderlich
      begruendung: "Pflicht greift erst ab 21 Beschäftigten"
      review_in_monaten: 12
```

Operatoren: `eq`, `neq`, `gte`, `lte`, `gt`, `lt`, `in`, `not_in` + Direktwert (= eq).
AND-Verknüpfung innerhalb eines `wenn`-Objekts. Erste passende Regel gewinnt.
Bei Profil-Lücke: Regel matcht NICHT (kein false-positive).

## Status-Modell (org_pflicht_status)

Pro `(org_id, pflicht_id)` ein Eintrag mit:

| Feld | Inhalt |
|---|---|
| `status` | `erforderlich`/`erfuellt`/`nicht-erforderlich`/`anlassbezogen`/`klaerung-noetig`/`in-arbeit` |
| `status_quelle` | `inferenz`/`manuell`/`dokument-import`/`ki-dialog`/`default` |
| `ueberschrieben_durch` | user_id (NULL = kein User-Override) |
| `ueberschrieben_am` | timestamp |
| `naechste_pruefung` | für Calendar-Mahnungen |
| `dokumente_links` | JSON-Array von Dokument-IDs |
| `notiz` | Inferenz-Begründung oder freier Text |

Jede Schreib-Op erzeugt einen History-Eintrag (alt + neu). **History-Tabelle ist
Append-Only** via DB-Trigger.

`bulk_upsert` respektiert User-Overrides: Pflichten mit `ueberschrieben_durch IS
NOT NULL` werden NICHT vom Inferenz-Run überschrieben — ADR 0004 Grundprinzip 2
hard-enforced.

## Endpunkte-Übersicht

```
GET  /health                                 → atlas: {loaded, version, counts}

# N1 Filter
GET  /api/cockpit/atlas/relevante-pflichten  → PflichtMitStatus[] (mit tier)

# N2 Inferenz
POST /api/cockpit/atlas/inferenz-run         → InferenzRunResult

# Score
GET  /api/cockpit/atlas/score                → ComplianceScore (mit Mock-Marker)

# Calendar
GET  /api/cockpit/atlas/calendar?horizon_days=180  → CalendarEntry[]

# Detail
GET  /api/cockpit/atlas/pflicht/{pflicht_id}       → PflichtDetailRead

# Profil
GET  /api/cockpit/atlas/profil                     → ProfilFelderRead
PUT  /api/cockpit/atlas/profil                     → atomar, Audit-Log

# Status-Override
POST /api/cockpit/atlas/status                     → User-Override
GET  /api/cockpit/atlas/status/{pflicht_id}/history → Audit-Trail
```

Alle Endpunkte: `require_role(inhaber|qmb)`, org_id aus Session.

## Frontend-Architektur

```
apps/web/
├── hooks/
│   ├── useAtlasProfil.ts        Profil GET/PUT mit debounced Auto-Save
│   └── useAtlasPflichten.ts     Pflichten + Score + Override + History + Detail
├── components/
│   ├── onboarding/
│   │   ├── ProfilWizard.tsx     6-Schritte-Wizard
│   │   └── ProfilFeld.tsx       Generischer Renderer (bool/int/enum/enum_array)
│   └── cockpit/
│       ├── PflichtenDashboard.tsx  Hauptseite mit Drip + Toggle + Pin
│       ├── PflichtCard.tsx          Karten- und Listen-Variante
│       ├── PflichtDetail.tsx        Side-Drawer mit 11 Sektionen
│       ├── BenchmarkWidget.tsx      Score + Median + Status-Verteilung
│       ├── StatusBadge.tsx          6 Status-Werte farbkodiert
│       └── TierBadge.tsx            A/B/C oder "—"
├── lib/
│   ├── api.ts                   getActiveOrgId(), apiFetch
│   └── profil-fields.ts         37-Felder-Definition (statisch)
└── app/(app)/
    ├── onboarding/profil/page.tsx   Wizard-Route
    └── cockpit/atlas/page.tsx       Dashboard-Route
```

## Test-Strategie

| Layer | Test-Anzahl | Inhalt |
|---|---|---|
| `tests/atlas/` | 22 | Loader + Filter + Inference Skelett + Integration mit echtem Atlas |
| `tests/test_org_pflicht_status.py` | 9 | Repository, Append-Only-History |
| `tests/test_cockpit_atlas_*.py` | 60+ | API-Endpunkte, Tenant-Isolation, Override-Schutz |
| `tests/test_score_calendar_followups.py` | 13 | Score nicht-bewertbar, Calendar Frequenz-Aliase |
| `tests/test_profil_wizard_followups.py` | 5 | Atomarität, Audit-Log, PUT-403 |

**Gesamt: 130+ Atlas-Sprint-Tests, alle grün.** Plus Bestand vor Phase 5
(Auth, Onboarding, Dokumente, Mappe, Billing, …).

## Was als nächstes ansteht

Siehe Epic [#280](https://github.com/FrohZeitTeam/QPR-2026/issues/280). Sinnvolle
nächste Sprints:

- **#256 Express-Modus** — Onboarding-Pfad ohne Drip für „Morgen-Prüfung"-Fälle
- **#260 Mitarbeiter-Delegation** — Pflicht an MA + Self-Service-Upload-Link
- **#261 Rollen-Dashboards** — DSB/QMB/PDL/Hygiene-spezifische Filter-Sichten
- **#252 Dokument-First-Import** — ZIP/PDF/DOCX → KI-Klassifikation → Atlas-Match
- **#255 Conversational-Q&A** — Anthropic Tool-Use mit Atlas als Functions
- **#263-#268 Document-Editor** — Tiptap-basierte editierbare Vorlagen
- **#269-#272 Mappen-Editor** — Drag&Drop-Strukturierung + Live-PDF
- **#273-#276 Auto-Pilot** — DGUV-Aushänge, Voice-Memo-Protokolle, Update-Push

## Referenzen

- ADRs: `apps/backend/atlas/ADR-0001-PIVOT.md`, `apps/backend/atlas/ADR-0004-ONBOARDING.md`
- qm-research-Repo (privat): https://github.com/lucasterix/qm-research
- Atlas-Pin-Stand: qm-research@`48a1e39` (siehe `apps/backend/atlas/VERSION`)
