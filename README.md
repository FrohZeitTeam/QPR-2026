# QPR-2026

**Macht ambulante Pflege- und Betreuungsdienste fit für die neue MD-Qualitätsprüfung ab 1. Juli 2026.**

Ab dem 1. Juli 2026 gelten die neuen Qualitätsprüfungs-Richtlinien (QPR) des
Medizinischen Dienstes für die ambulante Pflege — **Teil 1a** (ambulante
Pflegedienste, §71 Abs.1 SGB XI) und **Teil 1b** (ambulante Betreuungsdienste,
§71 Abs.1a SGB XI). Der Paradigmenwechsel von Dokumentationsvollständigkeit auf
**Ergebnisqualität** (neue A/B/C/D-Bewertung) verunsichert die Branche.

QPR-2026 ist ein **B2B-Multi-Tenant-SaaS**, das Dienste prüfungsfähig macht.

## Module (MVP)

1. **QPR-Readiness-Check** — Self-Assessment über die 5 Qualitätsbereiche,
   Ampel-Dashboard (grün/gelb/rot), Lückenliste, Readiness-Report (PDF).
2. **Prüfungsmappe** — Dokumente hochladen, nach Qualitätsbereich
   strukturieren, als prüffertige ZIP-Mappe mit Deckblatt/Inhaltsverzeichnis
   exportieren.
3. **Ereignis-/Risikolog** — Stürze, Beschwerden, Gewalt/Vernachlässigung etc.
   mit Maßnahmen-Tracking und Audit-Trail.

## Architektur

```
apps/
├── backend/      FastAPI + SQLAlchemy 2.0 + Alembic (api → services → repositories → models/schemas)
├── web/          Next.js (App Router, TS, Tailwind) — eingeloggtes Tool
└── marketing/    Astro — öffentliche Landing-/Preise-/Warteliste-Seite
infra/
└── dev/          docker-compose (backend + postgres)
docs/             qpr-fachgrundlagen.md (5 QB, Prüfablauf, A/B/C/D, Quellen)
```

**Multi-Tenant:** Ein *Pflegedienst* ist ein Tenant (`organization`) mit
mehreren Nutzern (Rollen `inhaber`, `qmb`, `pflegekraft`). Alle Daten sind
`org_id`-scoped; Cross-Tenant-Zugriff liefert 404. Auth via JWT in
HttpOnly-Cookies mit Refresh-Rotation + Reuse-Detection. Append-only Audit-Log
(DB-Trigger). Patterns übernommen aus dem Schwesterprojekt *famora*.

## Status

| Komponente | Stand |
|---|---|
| Backend (FastAPI) | ✅ 3 Module + Katalog/Readiness, **114 Tests grün** |
| Checklisten-Katalog | ✅ Teil 1a (5 QB) + Teil 1b (4 QB), versioniert, geseedet |
| Web-App (Next.js) | ✅ Auth/Onboarding, Dashboard, Readiness-Wizard, Mappe, Ereignislog |
| Marketing (Astro) | ✅ 9 Seiten |
| Infra (Docker) | ✅ dev-compose |
| KI-Module (Konzept-Generator, Fachgespräch-Simulator) | ⏳ später (nur im Datenmodell vorgesehen) |

## Setup (lokal)

### Backend
```bash
cd apps/backend
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.txt
alembic upgrade head
python -m seed.seed_checklists        # lädt die QPR-Kataloge (Teil 1a + 1b)
uvicorn app.main:app --reload         # http://localhost:8000/docs
pytest -q                             # 114 Tests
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
cd infra/dev && docker compose up    # Backend auf :8000, Migration + Seed automatisch
```

## Lizenz

Proprietär · © Fröhlich Dienste.
