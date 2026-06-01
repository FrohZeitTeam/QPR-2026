# QPR-2026 → QM-Cockpit

**Vom MD-Readiness-Tool zum digitalen QM-Cockpit für ambulante Pflegedienste.**

Ursprünglich: prüfungsfähig machen für die neue MD-QPR ab 1.7.2026.
Aktuell ([ADR 0001](apps/backend/atlas/ADR-0001-PIVOT.md)): die MD-Readiness ist der **Marketing-Anker**, das Produkt selbst ist ein **Compliance-Cockpit** über den ganzen Pflege-QM-Kanon — Arbeitsschutz, Hygiene, Datenschutz, Brandschutz, Erste Hilfe, Personalqualifikation, Patientenrechte, Medizinprodukte, Auto-Pilot-Aushänge etc.

Der Atlas (221 Pflichten, 207 Master, Schema v0.2.0) wird im separaten Repo [lucasterix/qm-research](https://github.com/lucasterix/qm-research) gepflegt und als versionierter Snapshot in `apps/backend/atlas/` gespiegelt.

## Architektur (Phase 5 — QM-Cockpit-Rebuild)

```
apps/
├── backend/                    FastAPI + SQLAlchemy 2.0 + Alembic
│   ├── app/atlas/              Atlas-Loader, Filter (N1), Inference (N2)
│   ├── app/api/cockpit_atlas.py 5 Atlas-Endpunkte (Filter, Inferenz, Score, Calendar, Detail, Profil, Status)
│   ├── app/models/org_pflicht_status.py  Status pro (Org, Pflicht) + Append-Only-History
│   ├── app/services/profil_wizard_service.py  37-Felder-Profil-Persistierung via OrgFact
│   ├── app/services/compliance_score.py  Score-Berechnung mit Branchen-Median-Mock
│   ├── app/services/calendar_generator.py  Mahn-Kalender aus pflicht.frequenz
│   └── atlas/                  qm-research-Snapshot (221 YAMLs + Profil-Vocabulary)
├── web/                        Next.js 14 App Router + TypeScript
│   ├── app/(app)/cockpit/atlas/  Pflichten-Dashboard
│   ├── app/(app)/onboarding/profil/  6-Schritte-Profil-Wizard
│   ├── components/cockpit/       PflichtenDashboard, PflichtCard, PflichtDetail, BenchmarkWidget, StatusBadge, TierBadge
│   ├── components/onboarding/    ProfilWizard, ProfilFeld
│   └── hooks/{useAtlasProfil, useAtlasPflichten}  GET/PUT/POST mit debounced Auto-Save
└── marketing/                  Astro — public Landing
infra/
└── dev/                        docker-compose (backend + postgres)
docs/                           Konzept, Persona-Tests, fachliche Grundlagen
```

**Multi-Tenant:** jeder Pflegedienst = `organization`. Alle Daten `org_id`-scoped via `CurrentContext`. Auth via JWT in HttpOnly-Cookies mit Refresh-Rotation. Append-only Audit-Logs für `audit_logs` UND `org_pflicht_status_history` (DB-Trigger SQLite + Postgres).

## Atlas-Integration

Der Atlas lebt versioniert in einem **separaten privaten Repo** ([lucasterix/qm-research](https://github.com/lucasterix/qm-research)). Beim Boot lädt `app.atlas.load_atlas()` alle YAMLs aus `apps/backend/atlas/`, validiert gegen `pflichten/_schema.json` v0.2.0 und stellt sie in-memory bereit. Update-Workflow:

```bash
git clone git@github.com:lucasterix/qm-research.git /tmp/qm-research   # einmalig
cd qpr-2026
bash apps/backend/scripts/sync_atlas.sh                                # Pflichten + Vocabulary spiegeln
pytest tests/atlas/                                                    # Integration verifizieren
git commit + push                                                      # Snapshot ist Repo-Inhalt
```

`/health` zeigt `atlas: {loaded, version, pflichten_count, master_pflichten, snapshot_date, schema_version}` — Boot-Status sofort sichtbar.

## Atlas-Endpunkte (alle unter `/api/cockpit/atlas/`)

| Endpoint | Inhalt |
|---|---|
| `GET /relevante-pflichten` | N1-Filter-Output: gefilterte Pflichten + Status |
| `POST /inferenz-run` | N2-Inferenz: schreibt status_vorschläge via bulk_upsert, respektiert User-Overrides |
| `GET /score` | Compliance-Score + Branchen-Median (Mock-Marker) + Vergleich-String |
| `GET /calendar?horizon_days=180` | Auto-generierter Mahn-Kalender aus `pflicht.frequenz` |
| `GET /pflicht/{id}` | Detail-View: Quelle, Cross-Refs (resolved), Sanktion, Verantwortlich, Frequenz, Nachweis, Recherche-Notiz |
| `GET /profil` | aktuelles Org-Profil + Liste geantworteter Felder |
| `PUT /profil` | Profil-Update (atomar, Audit-Log, 37 Felder via Pfad-Notation) |
| `POST /status` | User-Override mit grund + History-Eintrag |
| `GET /status/{id}/history` | Override-Historie mit user-email |

Alle Endpunkte: `require_role(inhaber|qmb)`, **org_id immer aus Session** (nie aus Body/Query), 503 bei nicht geladenem Atlas.

## Onboarding-Modell 2.0 ([ADR 0004](apps/backend/atlas/ADR-0004-ONBOARDING.md))

| Schicht | Inhalt |
|---|---|
| **1. Profil-First** | 37-Felder-Wizard aus `scope/profil-vocabulary.yaml`, debounced Auto-Save |
| **2. Inferenz-Engine** | `pflicht.inferenz`-Regeln liefern `status_vorschlag` mit Begründung |
| **3. Drip-Default** | Tag 1: nur Tier-A, Tag 7: + Tier-B (localStorage onboarding_started_at) |
| **4. Override jederzeit** | „Alles zeigen"-Toggle + Pin pro Pflicht + Status-Override-Form |
| **5. Audit-Trail** | Jeder Override → `org_pflicht_status_history` mit `alt_status`, `neu_status`, `geaendert_durch`, `grund` |

**Grundprinzip:** Inferenz ist Empfehlung, nie harter Status. Nichts ist gesperrt, nichts wird bevormundet.

## Status

**Backend Phase 5 Foundation:** ✅ Issues #245-#250 (Atlas-Snapshot, Status-Modell, N1/N2 APIs, Score, Calendar)
**Frontend Phase 5 Cockpit:** ✅ Issues #251-#262 (Profil-Wizard, Pflichten-Dashboard, Detail-Drawer, Drip, Override, Benchmark-Widget)
**Tests:** 130+ im Atlas-Sprint, Frontend tsc clean
**Atlas-Snapshot:** v0.2.0, 221 YAMLs, 207 Master + 14 Aliase, Pin auf [qm-research@48a1e39](https://github.com/lucasterix/qm-research/commit/48a1e39)

Restliche Roadmap-Issues siehe **[Epic #280](https://github.com/FrohZeitTeam/QPR-2026/issues/280)**.

## Setup

### Backend
```bash
cd apps/backend
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt
alembic upgrade head
python -m seed.seed_checklists                        # QPR-Kataloge (Teil 1a + 1b)
bash scripts/sync_atlas.sh                            # Atlas-Snapshot aktualisieren (optional)
uvicorn app.main:app --reload                         # http://localhost:8000/docs
pytest -q                                              # alle Tests
pytest -q tests/atlas/ tests/test_cockpit_atlas*.py   # nur Atlas-Sprint
```

### Web-App
```bash
cd apps/web
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev   # http://localhost:3000
```

### Marketing
```bash
cd apps/marketing && npm install && npm run dev
```

### Alles per Docker (Backend + Postgres)
```bash
cd infra/dev && docker compose up                       # Backend :8000, Migration + Seed automatisch
```

## Development Workflow — Lint & Quality-Gates (Issue #293)

CI hat einen `lint`-Job, der vor jedem `pytest` läuft und Deploy hart blockt.
Lokal vor jedem Commit ausführen, sonst rote PR:

**Python (Backend)**
```bash
cd apps/backend
ruff check app/ --select=F821                       # HARD: muss 0 sein (Undefined-Name)
ruff check app/ --select=E,F,W,B                    # SOFT: nur Reporter (Backlog ~1000)
bandit -r app/ -ll -ii                              # HARD: blockt bei Medium+High
pip-audit -r requirements.txt --strict              # SOFT: warn-only, bis Whitelist
```

**Frontend (Web)**
```bash
cd apps/web
npx tsc --noEmit                                    # HARD: TypeScript-Errors blocken
npx eslint .                                        # SOFT: ~16 Errors Backlog, bald HARD
npm audit --omit=dev --audit-level=high             # HARD: high+ CVE = Block
```

**Atlas (Pflicht-YAMLs)**
```bash
python apps/backend/scripts/validate_atlas_schema.py  # HARD: alle 221 YAMLs gegen _schema.json
```

Strategie: harte Block-Gates nur für echte Defekte (Undefined-Name, kaputtes TS,
Schema-Verletzung, bekannte CVE). Soft-Gates schreien laut in PR-Annotations,
blockieren aber nicht — sonst würde der Bestand jede Lieferung verhindern.
Ziel: Backlog schrittweise abbauen, dann Soft → Hard hochziehen.

## Deployment

`feat/qpr-mvp`-Branch löst GitHub Actions deploy.yml aus → Hetzner-VM mit `docker compose pull/up`. `/health` zeigt deployed Atlas-Version. Atlas-Validierung läuft als separater Workflow `atlas-sync.yml` bei jedem `apps/backend/atlas/`-Push.

## Lizenz

Proprietär · © Fröhlich Dienste.
