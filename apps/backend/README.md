# QPR-2026 Backend

FastAPI + SQLAlchemy 2.0 + Alembic + JWT (HttpOnly-Cookies, Refresh-Rotation) + Multi-Tenant (org_id).

## Setup

```bash
# Venv anlegen und Abhängigkeiten installieren
export PATH="$HOME/.local/bin:$PATH"
cd apps/backend
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt

# .env anlegen
cp .env.example .env
# SECRET_KEY setzen (mindestens 32 Zeichen)

# Datenbank migrieren (SQLite lokal oder PostgreSQL via DATABASE_URL)
alembic upgrade head

# Server starten
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q
```

## Umgebungsvariablen (Auszug)

| Variable | Default | Beschreibung |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./qpr_local.db` | DB-Connection-String |
| `SECRET_KEY` | `change-me` | JWT-Signierungsschlüssel (min. 32 Zeichen) |
| `ACCESS_COOKIE_NAME` | `qpr_access` | Name des Access-Token-Cookies |
| `REFRESH_COOKIE_NAME` | `qpr_refresh` | Name des Refresh-Token-Cookies |
| `CORS_ORIGINS` | `http://localhost:3000` | Erlaubte Origins (CSV) |
| `SENTRY_DSN` | `` | Sentry-DSN (leer = deaktiviert) |
| `READINESS_GREEN_THRESHOLD` | `0.85` | Grün-Schwelle für QPR-Ampel |
| `READINESS_YELLOW_THRESHOLD` | `0.6` | Gelb-Schwelle für QPR-Ampel |

## Architektur

```
app/
  api/          # FastAPI-Router (auth, org, me, config)
  core/         # Settings, Security, Auth-Dependencies, Logging, Rate-Limit, Middleware
  db/           # SQLAlchemy Base + Session
  models/       # ORM-Modelle (Organization, User, RefreshToken, AuditLog)
  repositories/ # DB-Zugriff (kein Business-Logic)
  schemas/      # Pydantic-Schemas (Request/Response)
  services/     # Business-Logic (auth_service, org_service, audit_service, password_policy)
migrations/     # Alembic-Migrationen
tests/          # pytest-Tests
```

## Rollen

| Rolle | Beschreibung |
|---|---|
| `inhaber` | Vollzugriff auf die eigene Organisation |
| `qmb` | Qualitätsmanagementbeauftragter, kann Member einladen |
| `pflegekraft` | Lesezugriff, keine Admin-Funktionen |
