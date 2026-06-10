# QPR-2026 — Produktions-Deployment (Hetzner, Koexistenz)

Dieser Stack ist so gebaut, dass er **neben anderen Apps** auf demselben Server
(188.245.172.75) läuft, ohne sich in die Quere zu kommen:

| Maßnahme | Umsetzung |
|---|---|
| Eigener Compose-Namespace | `name: qpr-prod` → Container/Volumes mit `qpr_*_prod` |
| Keine Port-Kollision | App-Ports nur an `127.0.0.1` (8090/3010/4322), frei wählbar in `.env` |
| Eigenes Netz | `qpr_prod_net` (172.28.0.0/16), getrennt von anderen Stacks |
| Eigene DB | dedizierter Postgres-Container **ohne Host-Port** (nur intern) |
| Kein eigener 80/443 | der **vorhandene** Reverse-Proxy terminiert TLS und leitet weiter |

## Architektur

```
Internet ──TLS──▶ [vorhandener Host-nginx]
                       │  app.domain  → 127.0.0.1:3010 (Web)  +  /api,/auth,/health → 127.0.0.1:8090 (Backend)
                       │  domain      → 127.0.0.1:4322 (Marketing, statisch)
                       ▼
              ┌─ qpr_prod_net (172.28.0.0/16) ─────────────┐
              │  qpr_web_prod   :3000                       │
              │  qpr_backend_prod :8000 ─▶ qpr_postgres_prod│
              │                          └▶ qpr_redis_prod  │
              │  qpr_marketing_prod :80                     │
              │  Volumes: qpr_prod_pgdata, qpr_prod_docstore│
              └─────────────────────────────────────────────┘
```

### Redis (Rate-Limit-Storage, Issue #217)

Mehrere uvicorn-Worker (`QPR_WORKERS=4`) teilen sich die slowapi-Counter über
einen dedizierten Redis-Container (`qpr_redis_prod`, `redis:7-alpine`, nur
intern, kein Port-Mapping, kein Persistenz-Volume — der Rate-Limit-State darf
nach Neustart leer sein). Ohne zentralen Storage hielte jeder Worker eigene
In-Memory-Counter und das Login-Limit von z. B. 5/Minute würde effektiv zu
4×5/Minute. Eine Startup-Assertion in `app/main.py` refused den Backend-Start,
falls `QPR_WORKERS>1` und `LIMITER_STORAGE_URI` leer/`memory://` ist.

Single-Host/Pfad-basiert (empfohlen): Web-App und API unter **einem** Host →
Cookies bleiben gleich-origin (`COOKIE_SAMESITE=lax`), kein CORS-Sonderfall.

## Erstinstallation

```bash
# 1) Code auf den Server holen (z. B. /opt/qpr) und in den Ordner wechseln
cd /opt/qpr/infra/prod

# 2) Env anlegen + Secrets erzeugen
cp .env.prod.example .env
#   SECRET_KEY:               openssl rand -hex 32
#   POSTGRES_PASSWORD:        openssl rand -base64 24
#   STORAGE_ENCRYPTION_KEY:   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
$EDITOR .env

# 3) Freie Ports prüfen (dürfen NICHT von anderen Apps belegt sein)
ss -ltnp | grep -E '8090|3010|4322' || echo "frei"

# 4) Stack bauen + starten
docker compose -f docker-compose.prod.yml up -d --build

# 5) Health prüfen
curl -fsS http://127.0.0.1:8090/health && echo OK
docker compose -f docker-compose.prod.yml ps
```

## Reverse-Proxy anbinden (vorhandener Host-nginx)

```bash
sudo cp nginx/qpr-app.conf.example       /etc/nginx/sites-available/qpr-app.conf
# server_name + (später) TLS anpassen, dann aktivieren:
sudo ln -s /etc/nginx/sites-available/qpr-app.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
# Marketing analog mit nginx/qpr-marketing.conf.example (eigene Domain).
```

> Läuft als Reverse-Proxy **Traefik/Caddy** statt nginx: gleiche Routen abbilden
> (`/api`,`/auth`,`/health` → `127.0.0.1:8090`, Rest → `127.0.0.1:3010`) und
> `X-Forwarded-For`/`-Proto` setzen.

## Domain & TLS nachrüsten

1. DNS-A-Record der (Sub-)Domain auf `188.245.172.75`.
2. `sudo certbot --nginx -d app.DEINEDOMAIN.de` (erzeugt den 443-Block).
3. In `.env`: `COOKIE_SECURE=true`, `CORS_ORIGINS=https://app.DEINEDOMAIN.de`.
   Nur bei Subdomain-Split zusätzlich `NEXT_PUBLIC_API_URL=https://api.DEINEDOMAIN.de`.
4. `docker compose -f docker-compose.prod.yml up -d --build web backend`
   (Web neu bauen, weil `NEXT_PUBLIC_API_URL` zur Build-Zeit inlined wird).

## Updates ausrollen

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
# Migrationen + Katalog-Seed laufen idempotent im Backend-Entrypoint.
```

## Backups

`backup.sh` sichert Postgres-Dump + Dokument-Volume und rotiert nach 14 Tagen.
Per Cron (täglich 03:30):

```cron
30 3 * * *  cd /opt/qpr/infra/prod && ./backup.sh >> /var/log/qpr-backup.log 2>&1
```

Restore (DB): `gunzip -c db-STAMP.sql.gz | docker exec -i qpr_postgres_prod psql -U qpr qpr`

## MD-Stichtag-Funnel (Drip 1.7.2026)

Stuendlicher Cron-Lauf — der Service ist idempotent (UNIQUE org_id+milestone)
und tut ausserhalb der T-30/T-14/T-7/T-1-Fenster faktisch nichts. Lieber
stuendlich als taeglich, weil so ein verpasster Cron-Slot von der naechsten
Stunde nachgeholt wird.

```cron
0 * * * *  cd /opt/qpr/infra/prod && \
  ./cron_wrap.sh md_funnel \
    docker exec qpr_backend_prod python -m app.services.md_funnel_service \
    >> /var/log/qpr-cron.log 2>&1
```

## Auto-Pilot-Scheduler (DGUV-Aushänge + Weiterbildungs-Tracker, A6)

Täglicher Lauf um 07:30 — seedet fehlende Weiterbildungs-Tracker-Jobs
(jede Org mit Weiterbildungs-Einträgen) und arbeitet alle fälligen
`auto_pilot_jobs` ab. Beide Job-Services sind idempotent (DGUV: Jahres-Dedupe;
Tracker: Audit-Log-Dedupe pro Tag) — ein doppelter Lauf verschickt nichts doppelt.

```cron
30 7 * * *  cd /opt/qpr/infra/prod && \
  ./cron_wrap.sh auto_pilot \
    docker exec qpr_backend_prod python -m app.services.auto_pilot.scheduler \
    >> /var/log/qpr-cron.log 2>&1
```

Der `cron_wrap.sh`-Wrapper schreibt eine `[cron_wrap] FAIL …`-Zeile, die das
Monitoring (Promtail/Loki) zum Alert nimmt — bitte den Marker NICHT umbenennen.

## Deploy-Pipeline (CI/CD, Issue #221)

Der GitHub-Actions-Workflow `.github/workflows/deploy.yml` deployt nicht direkt,
sondern in **drei** Stufen:

1. **`test`** — pytest (Backend) + `npm ci && npm run build` (Web + Marketing).
   Schlägt einer dieser Schritte fehl, läuft `deploy` **nie** an.
2. **`deploy`** (nur wenn `test` grün):
   - rsync Quellcode auf den Server,
   - **Pre-Deploy-Snapshot**: aktuelle `qpr-prod/*:latest`-Images werden zu
     `qpr-prod/*:previous` umgehängt (Rollback-Anker) + `pg_dump` nach
     `/var/lib/qpr-backups/pre-deploy/db-pre-<STAMP>-<SHA7>.sql.gz` (Retention 20),
   - `docker compose build`, danach jedes Image zusätzlich mit dem Git-SHA
     taggen (`qpr-prod/backend:<SHA>`, …),
   - `docker compose up -d`,
   - **Healthcheck** in drei Schritten: `GET /health` (Backend) + `HEAD /login`
     (Web) + `HEAD /preise` (Marketing). Schlägt ein Schritt fehl, wird der
     betroffene Service per `docker compose restart` neu gestartet und das
     Deploy als rot markiert.
3. **`rollback`** — separater Job, **nur** über *Run workflow* auslösbar mit
   dem Input `sha` (Git-SHA eines früheren Deploys oder Alias `previous`).
   Der Job hängt `qpr-prod/{backend,web,marketing}:<sha>` auf `:latest` zurück
   und ruft `docker compose up -d` auf.

### Rollback ausführen

```bash
# Letzten Stand vor dem aktuellen Deploy wiederherstellen:
gh workflow run "Deploy zu Produktion (Hetzner)" -f sha=previous

# Oder gezielt auf einen alten Commit:
gh workflow run "Deploy zu Produktion (Hetzner)" -f sha=<voller-git-sha>
```

Voraussetzung: Das Image `qpr-prod/<service>:<sha>` ist auf dem Server noch
vorhanden (`docker images qpr-prod/backend`). Da nur `:latest`/`:previous`
sowie SHA-Tags lokal gehalten werden, lohnt sich gelegentliches Aufräumen
mit `docker image prune` — **nicht** während eines Deploys.

**Fallback ohne GitHub-Actions** (Runner-Ausfall, kein Internet vom Laptop):
direkt auf dem Host ausführen — derselbe Effekt wie der CI-`rollback`-Job:

```bash
ssh root@188.245.172.75 '/root/qpr/infra/scripts/rollback.sh previous'
ssh root@188.245.172.75 '/root/qpr/infra/scripts/rollback.sh <git-sha>'
ssh root@188.245.172.75 '/root/qpr/infra/scripts/rollback.sh <git-sha> backend'  # nur ein Service
```

Das Skript prüft die Image-Tag-Existenz, biegt `:latest` um, ruft
`docker compose up -d --force-recreate` und macht einen 30-s-Healthcheck
gegen `/health`. Smoke-Tests dazu: `bash infra/scripts/tests/test_rollback.sh`.

### Pre-Deploy-Backups

Verzeichnis: `/var/lib/qpr-backups/pre-deploy/` (Container-Host).
Aufbewahrung: 20 jüngste Dumps (`ls -1t | tail -n +21 | xargs rm`).
Diese Snapshots ergänzen das tägliche `backup.sh` (siehe Abschnitt *Backups*)
und greifen *vor* jedem Deploy.

### Container-Healthchecks (`docker-compose.prod.yml`)

| Service   | Probe                                  | Hinweis |
|-----------|----------------------------------------|---------|
| postgres  | `pg_isready`                           | bestand vorher |
| backend   | `curl http://localhost:8000/health`    | bestand vorher |
| web       | `wget --spider http://localhost:3000/login`  | neu — BusyBox-`wget` im node-alpine |
| marketing | `wget --spider http://localhost/preise`      | neu — BusyBox-`wget` im nginx-alpine |

## Sicherheits-Checkliste vor Echtbetrieb

- [ ] `SECRET_KEY`, `POSTGRES_PASSWORD` stark & einmalig
- [ ] `STORAGE_ENCRYPTION_KEY` gesetzt (sonst Klartext-Ablage) + Key sicher verwahrt
- [ ] `LIMITER_STORAGE_URI=redis://redis:6379/0` gesetzt (Issue #217 — verpflichtend bei QPR_WORKERS>1)
- [ ] Domain + TLS aktiv, danach `COOKIE_SECURE=true`
- [ ] `QPR_FORWARDED_ALLOW_IPS` = Proxy-Quelle (Default-Gateway 172.28.0.1) — kein `*`
- [ ] `SENTRY_DSN` gesetzt (Fehler-Monitoring)
- [ ] Backup-Cron eingerichtet + 1× Restore getestet
- [ ] AVV/Datenschutzerklärung juristisch finalisiert (organisatorisch, s. Projekt-Memo)
```
