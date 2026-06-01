# CLAUDE.md — Project-Specific Instructions

This file gives Claude (and other AI coding assistants) the context needed to
work productively in this repo. Read it before making non-trivial changes.

## Project at a Glance

**QPR-2026 → QM-Cockpit** — B2B-Multi-Tenant-SaaS, das ambulante Pflegedienste
auf die neue MD-Qualitätsprüfung (1.7.2026) vorbereitet UND einen breiteren
Compliance-Atlas (221 Pflichten) abdeckt. Pivot dokumentiert in
`apps/backend/atlas/ADR-0001-PIVOT.md` (= im Atlas-Snapshot mitgespiegelt).

Stack: FastAPI + SQLAlchemy 2.0 + Alembic Backend · Next.js 14 App-Router Frontend
· Astro Marketing · Postgres/SQLite · Docker.

## Wichtige Architektur-Regeln

### 1. Multi-Tenant via `org_id`
- Jede DB-Query MUSS `org_id` filtern (UNIQUE Constraints sind nur Backup).
- `org_id` kommt IMMER aus `CurrentContext` (Session-Cookie), NIE aus Body/Query/Path.
- Tenant-Isolations-Tests prüfen, dass Org-B keine Org-A-Daten sieht.

### 2. Atlas ist read-only
- Pflicht-YAMLs unter `apps/backend/atlas/` sind ein **Snapshot** aus dem
  qm-research-Repo (privat, lucasterix/qm-research). VERSION-Datei pinnt den
  Commit-Hash.
- Update über `bash apps/backend/scripts/sync_atlas.sh` — NIE manuell editieren.
- Status pro (Org, Pflicht) lebt in der Produkt-DB (`org_pflicht_status`), nicht
  im Atlas.

### 3. ADR 0004 Grundprinzip 2: keine Bevormundung
- Inferenz-Status (`status_quelle='inferenz'`) ist EMPFEHLUNG, nie harter Status.
- User-Overrides (`ueberschrieben_durch IS NOT NULL`) werden vom Bulk-Inferenz
  geSCHÜTZT (siehe `org_pflicht_status_repository.bulk_upsert`).
- Frontend zeigt Drip-Default mit „Alles zeigen"-Toggle + Pin-Funktion.

### 4. Append-Only-Audit
- `audit_logs` und `org_pflicht_status_history` haben DB-Trigger gegen UPDATE/DELETE
  (SQLite + Postgres).
- Profil-Updates (PUT /profil) erzeugen `action="profil.update"`-Eintrag.
- Status-Overrides erzeugen History-Eintrag mit `alt_status`/`neu_status`/`grund`.

### 5. Atlas-Booting
- `app.main.py` `@on_event("startup")` lädt den Atlas in `app.state.atlas_repo`.
- Bei Schema-Fehlern: Warning-Log + `atlas_repo=None` → `/health` zeigt `loaded:false`.
- Atlas-Endpunkte antworten 503 wenn `atlas_repo=None` (nie 500).

### 6. Atlas-Reifegrad-Workflow (ADR 0005)
Jede Pflicht-YAML hat `status.atlas_reife` (required). Werte:

- `entwurf` (Default) — KI-recherchiert, juristisch UNGEPRUEFT.
  **Im Live-Cockpit AUSGEBLENDET.** Nur Admin/R&D-Endpoints sehen sie.
- `review` — In juristischer Pruefung. Im Cockpit NUR mit Disclaimer.
- `freigegeben` — Juristisch freigegeben, regulaer im Cockpit.

**Live-Filter ist standardmaessig aktiv:**
- `AtlasRepository.master_pflichten` → liefert nur `review`+`freigegeben`.
- Alle Live-Endpoints (cockpit_atlas, cockpit_chat, auto_pilot, generator)
  nutzen diese Property → kein manueller Filter notwendig.
- Wer Entwuerfe sehen muss (R&D-Dashboard, Admin-Tabelle, Tests):
  `repo.get_all_including_entwurf()`.

**Override per Settings:**
- `settings.atlas_reife_filter='live'` (Default) — Filter aktiv.
- `settings.atlas_reife_filter='all'` — Filter aus, nur fuer Dev/CI/R&D.

**Workflow neue Pflicht:**
1. Atlas-Crawler erzeugt YAML mit `atlas_reife: entwurf` → kein Cockpit-Impact.
2. Reviewer prueft, hebt auf `review` → Cockpit sichtbar mit Disclaimer.
3. Jurist gibt frei → `freigegeben`.

**R&D-Dashboard:**
- `GET /api/admin/atlas/reife-stats` → Verteilung der Reifegrade.
- `GET /api/admin/atlas/pflichten` → alle Master-Pflichten inkl. Entwurf.

**Migration neuer Pflichten:** `python apps/backend/scripts/atlas_reife_set_default.py`
setzt `entwurf` auf YAMLs ohne Feld und hebt kuratierte P0-IDs auf `review`.
Niemals downgraden — `freigegeben` bleibt stabil bei Re-Runs.

## Test-Setup

```bash
cd apps/backend
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib PYTHONPATH=. .venv/bin/python -m pytest -x -q
```

**Atlas-Sprint-Tests (130+):**
```bash
pytest -q tests/atlas/ \
         tests/test_org_pflicht_status.py \
         tests/test_cockpit_atlas*.py \
         tests/test_score_calendar_followups.py \
         tests/test_profil_wizard_followups.py
```

**Frontend smoke:**
```bash
cd apps/web && npx tsc --noEmit && npm run build
```

### Fixtures (`tests/conftest.py`)
- `db_session` — in-memory SQLite, `Base.metadata.create_all` legt Tabellen + Trigger an
- `client` — `TestClient` mit `get_db`-Override auf `db_session`
- `onboarded_org` — onboardet eine Org via `POST /api/org/onboard`, gibt User-JSON zurück
- **Wichtig**: `onboarded_org` gibt User-JSON, nicht Org-Objekt. Org-ID per
  `db_session.query(Organization).first().id` holen.
- `second_org_client` — zweiter Client mit eigener Cookie-Jar für Tenant-Tests.

### Atlas in Tests
- `requires_atlas` Skip-Marker für Tests, die echten Snapshot brauchen
- Synthetisch-Atlas-Tests bauen `Pflicht`-Objekte mit fixed `Geltungsbereich`+`PflichtInhalt`
- Test-Helfer `_force_atlas_loaded(client)`: setzt `app.state.atlas_repo = object()` für 503-Wache-Bypass
- Test-Helfer `_atlas_with_pflicht(client, pid)`: FakeRepo mit einer Pflicht für API-Tests

## Code-Style

### Backend (Python)
- Type-hints überall, Pydantic v2 BaseModel
- Repository-Pattern: `app.repositories.<thema>_repository.py` mit puren CRUD-Funktionen
- Services: `app.services.<thema>_service.py` für orchestrierte Geschäftslogik
- API-Endpunkte: dünn, validieren + delegieren, kein DB-Code direkt im Endpoint
- **403 vs 404 vs 503**: 403 = User darf nicht, 404 = Resource existiert nicht, 503 = Atlas nicht geladen
- Atomare Writes: Validierung VOR Schreiben (z.B. `apply_profil_update`), wenn ein Feld kaputt → keiner committed
- Pydantic `extra='ignore'` für Read-Schemas auf Atlas-Felder (Atlas-Schema kann wachsen)

### Frontend (TypeScript)
- `"use client"`-Direktive für interaktive Components
- Hooks: `apps/web/hooks/use*.ts` — kapseln API-Calls + State, getypte Promise-Returns
- localStorage-Keys: IMMER `<feature>_${orgId}`-Suffix für Multi-Mandant (siehe `orgKey`-Helper in PflichtenDashboard)
- `getActiveOrgId()` aus `@/lib/api` gibt aktuelle Org-ID oder null
- ESLint + tsc müssen clean sein vor Commit
- Tailwind-Farb-Konvention: `petrol-*` (Primär), `amber-*` (Warning), `red-*` (Error), `gray-*` (Neutral)

### Pydantic-Konventionen
- Read-Schemas haben `model_config = ConfigDict(from_attributes=True, extra='ignore')`
- Write-Schemas haben implizit `extra='forbid'` (Default)
- Literal-Types für Status/Quelle statt SQL-Enums (Atlas-erweiterbar)

## Lint-Gate-Philosophie (Issue #293)

CI hat einen `lint`-Job, der VOR `test` läuft und Deploy blockt. Zweistufiges Modell:

- **HARD-Block** (rote PR, Deploy verhindert): F821 (Undefined Name), `tsc --noEmit`,
  Atlas-Schema-Validate (`scripts/validate_atlas_schema.py`), `bandit -ll -ii`
  (Medium+), `npm audit --audit-level=high`.
- **SOFT/Warn** (nur Annotations, kein Block): voller Ruff-Rule-Set (E/F/W/B),
  ESLint (16 Errors + 14 Warnings Bestand), `pip-audit`. Wird scharf geschaltet,
  sobald Backlog abgebaut ist.

Warum so: ein hartes „alles muss clean sein"-Gate würde bei ~1000 ruff-E501-Issues
und 16 ESLint-react/no-unescaped-entities-Errors jede PR sofort blocken. Stattdessen
blockt nur, was echte Korrektheits-Defekte sind. Die Soft-Gates schreien laut im
PR-Log und schaffen sozialen Druck, ohne Lieferung zu blockieren.

Lokal vor Commit:
```bash
cd apps/backend && ruff check app/ --select=F821                # muss 0 sein
cd apps/web     && npx tsc --noEmit && npx eslint .             # tsc muss 0 sein
python apps/backend/scripts/validate_atlas_schema.py            # muss 0 sein
```

## Deploy-Safety (Spill-Pravention)

Am 2026-06-01 wurde versehentlich QPR-Code nach `/opt/famora/repo/` synchronisiert
(Multi-Repo-Crossover). Seitdem gilt:

- **NIEMALS** `rsync` direkt aufrufen, wenn das Ziel auf dem Prod-Host liegt.
  Stattdessen IMMER ueber den Wrapper:
  ```bash
  infra/scripts/deploy-rsync.sh <source-dir> <target-dir> [extra-rsync-args]
  ```
- Erlaubte Ziel-Pfade (Whitelist im Wrapper, Regex
  `^/opt/qpr/(apps/(backend|web|marketing)|infra)(/|$)`):
  - `/opt/qpr/apps/backend`
  - `/opt/qpr/apps/web`
  - `/opt/qpr/apps/marketing`
  - `/opt/qpr/infra`
- Jeder andere Pfad (inkl. `/opt/famora/...`, `/opt/qpr/../etc`,
  `/root/qpr-test`) wird mit `exit 99` geblockt + Sentry-Capture
  (`tag:deploy_guard`).
- Origin-Check: Source-Repo muss `FrohZeitTeam/QPR-2026` sein. Famora-Working-Copy
  → Wrapper blockt.
- Compose-Check: Wenn Source `docker-compose.prod.yml` enthaelt, muss diese
  `image: qpr-prod/...` referenzieren.
- Tests: `bash infra/scripts/tests/test_deploy_rsync.sh` (7 Cases, alle gruen
  vor Commit).
- Hintergrund + Lessons Learned: `docs/deploy-safety-adr.md` (ADR-0009).

Wenn ein neuer Whitelist-Pfad noetig ist (z.B. `/opt/qpr/apps/admin`):
1. Regex in `deploy-rsync.sh` erweitern
2. Test-Case in `test_deploy_rsync.sh` hinzufuegen
3. ADR-0009 mit Aenderungs-Notiz updaten

## Commit + Push

- Commits direkt auf `feat/qpr-mvp` (Branch der CI/CD triggert)
- Format: `feat(<scope>): <kurz> #<issue-nummer>` oder `fix(<scope>): <Review-Findings #N abgearbeitet>`
- Body: was sich verändert hat + warum (besonders Designentscheidungen)
- `Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>` für Claude-Mitarbeit
- KEINE Force-Pushes auf `main` oder `feat/qpr-mvp` ohne explizite Anweisung

## Workflow für neue Features

1. Lies das Issue (`gh issue view <N>`), prüfe Akzeptanz-Kriterien
2. **Backend zuerst**, dann Frontend — Frontend kann erst stabil testen wenn API
   sich nicht mehr ändert
3. Test-First wenn möglich, sonst zeitnah Test-Coverage
4. **Cross-Modell-Review** für nicht-triviale Sprints: ein Implementations-Agent
   + ein Review-Agent (anderes Modell wenn möglich). Reviewer-Befunde fallen
   oft in 4 Klassen:
   - Atomarität / Datenkonsistenz → IMMER fixen
   - Tenant-Isolation → IMMER fixen
   - Performance N+1 / O(N²) → fixen wenn betroffen
   - UX-Polish → Backlog
5. Issue schließen mit Verweis auf Commit-SHA + 1-Zeilen-Zusammenfassung

## Atlas-Workflow (qm-research)

Wenn der Atlas geupdated werden muss (neue Pflichten, Inferenz-Regel-Korrekturen,
Schema-Erweiterung):

1. **NICHT** `apps/backend/atlas/` direkt editieren
2. Pull-Request am qm-research-Repo (lucasterix/qm-research, separate Privat-Repo)
3. Nach Merge in qm-research: `bash apps/backend/scripts/sync_atlas.sh` läuft
   im QPR-Repo und spiegelt neuen Stand
4. VERSION-Datei wird automatisch aktualisiert (qm-research-Commit-Hash)
5. CI-Workflow `atlas-sync.yml` validiert Schema beim Push
6. Test-Run + Commit + Push

## Häufige Stolperfallen

- **PyYAML lädt ISO-Dates als `datetime.date`** — `_normalize_dates()` in
  `app/atlas/loader.py` konvertiert zurück für JSON-Schema-Validierung.
- **Pydantic + `extra='allow'`** — Atlas-Pflicht-Modell ist tolerant; aber
  `model_extra`-Felder kommen NICHT in `.model_dump()` außer du iterierst sie
  explizit. Sanktion, recherche_notiz, abhaengigkeiten leben dort.
- **Dependency-Override-Leak im Test** — `app.dependency_overrides[get_db] = ...`
  IMMER mit `try/finally` zurücksetzen (siehe Pattern in `test_profil_wizard_followups.py`).
- **Test-Isolation bei `app.state.atlas_repo`** — Mutation bleibt in der Session
  bestehen. Test-Helper `_atlas_with_pflicht` setzt neu, aber Tests sollten
  defensiv arbeiten (try/finally).
- **`_overlay_org_facts` + Sub-Dict-Pattern** — Profil-Wizard speichert
  `atlas.org_bestehende_rollen.pdl` als einzelne OrgFact-Zeile. `_overlay_org_facts`
  merge't das ins dict-Feld statt `setattr` zu rufen.
- **Frontend extra Org-Suffix** — wenn du localStorage nutzt, **immer**
  `orgKey('feature')` verwenden, nicht plain Keys. Sonst leaken Pins/Toggles
  zwischen Mandanten.

## Links

- **Atlas-Repo (privat):** https://github.com/lucasterix/qm-research
- **QPR-Repo:** https://github.com/FrohZeitTeam/QPR-2026
- **Epic Phase 5:** https://github.com/FrohZeitTeam/QPR-2026/issues/280
- **ADRs:**
  - `apps/backend/atlas/ADR-0001-PIVOT.md` — Pivot zum QM-Cockpit
  - `apps/backend/atlas/ADR-0004-ONBOARDING.md` — Onboarding-Modell 2.0
  - `apps/backend/atlas/ADR-0005-REIFEGRAD.md` — Live-Filter `review|freigegeben`
  - `apps/backend/atlas/ADR-0006-TEMPLATES.md` — Atlas-Template-File-Infrastructure

## Atlas-Templates (Workflow)

- Templates liegen als Files unter `apps/backend/atlas/templates/{pflicht_id}/{kind}.{ext}`
  (kind: `aushang|sop|nachweis|formular|konzept|infoblatt`).
- Pro Pflicht-Verzeichnis eine `_meta.yaml` (Titel, Variablen, last_review).
- Neue Vorlagen entstehen in `qm-research/templates/` und werden via
  `bash apps/backend/scripts/sync_atlas.sh` ins Backend gespiegelt — kein Deploy,
  nur Container-Restart, damit der In-Memory-Index `templates_by_pflicht_id`
  neu gebaut wird.
- Fallback fuer Pflichten ohne eigene Vorlage: `templates/_default/stub.html`,
  vom UI sichtbar als "Stub verfuegbar".
