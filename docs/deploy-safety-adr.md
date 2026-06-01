# ADR-0009: Deploy-Safety nach dem Famora-Spill (2026-06-01)

**Status:** Akzeptiert
**Datum:** 2026-06-01
**Autor:** Tech-Lead + Senior-Implementer-Agent
**Scope:** infra/scripts/deploy-rsync.sh, CI-Deploy-Jobs

## Kontext

Am 2026-06-01 hat ein Agent waehrend eines Multi-Repo-Sessions versehentlich einen
Build aus dem QPR-2026-Repo per `rsync` nach `/opt/famora/repo/` synchronisiert.
Auf dem Prod-Host (`famora-prod`, Hetzner CPX22 188.245.172.75) liegen sowohl der
QPR-Stack als auch der Famora-Verhinderungspflege-Stack — beide Projekte teilen
sich Host, Caddy und Docker-Daemon. Der Agent hatte beide Repos lokal ausgecheckt
(QPR + Famora), in der Multi-Repo-Verwirrung sind QPR-Files in den Famora-Pfad
geflossen. Folgen:

- Famora-Container starteten nach `docker compose up -d` mit QPR-Backend-Code im
  Image-Build-Context → Bind-Mount-Konflikt, Famora-Healthcheck 5 Minuten rot.
- Manueller Rollback per restic-Snapshot, dauerte ~20 min.
- Kein Datenverlust, kein Kunden-Impact (Wartungs-Slot war zufaellig aktiv).

## Entscheidung

Wir bauen technische Guard-Rails, die einen Wiederholungs-Spill **physisch
unmoeglich** machen, statt nur eine Konvention zu dokumentieren. Konkret:

1. **Whitelist-Wrapper** `infra/scripts/deploy-rsync.sh`:
   - Target-Pfad muss matchen
     `^/opt/qpr/(apps/(backend|web|marketing)|infra)(/|$)`.
   - Path-Traversal (`..`) wird explizit geblockt.
   - Bei Mismatch: hartes `exit 99` mit klarer Fehler-Meldung +
     `/var/log/qpr-deploy.log` + Sentry-Capture (Level=error, Tag=deploy_guard).

2. **Origin-Check**: Source-`.git/config` muss `FrohZeitTeam/QPR-2026` oder
   `QPR-2026` enthalten — sonst abort. CI-Tarballs ohne `.git/config` werden mit
   einem WARNING durchgelassen (sonst killen wir die GitHub-Actions-Pipeline).

3. **Compose-File-Check**: Wenn `docker-compose.prod.yml` im Source-Tree liegt,
   MUSS sie mindestens ein `image: qpr-prod/...`-Entry haben. Famora-Compose
   nutzt `famora-backend:latest`, Institutionscan nutzt `institutionscan:*` —
   beide fallen damit raus.

4. **TTY-Confirmation** mit 5s-Timeout (default=N). In Headless/CI durchgelassen,
   weil Guards 1-3 schon scharf sind und ein interaktiver Prompt im CI haengen
   wuerde.

5. **CI-Integration**: Der Deploy-Workflow ruft `deploy-rsync.sh` statt direkt
   `rsync` auf. `QPR_DEPLOY_NOCONFIRM=1` ueberspringt den TTY-Prompt im Runner.

## Konsequenzen

**Positiv:**
- Ein Agent kann nicht mehr versehentlich nach `/opt/famora/...` syncen — das
  Skript bricht ab, bevor `rsync` ueberhaupt startet.
- Origin-Check fangt den Fall ab, dass jemand mit dem Famora-Working-Copy ein
  `deploy-rsync.sh` gegen `/opt/qpr/apps/backend` faehrt.
- Sentry-Capture macht jeden Guard-Hit sofort sichtbar (Alerting in Sentry auf
  `tags:deploy_guard` einrichten).

**Negativ / Kosten:**
- Wer einen neuen Whitelist-Pfad braucht (z.B. `/opt/qpr/apps/admin`), muss das
  Regex im Wrapper anpassen + Tests dazu schreiben.
- Compose-File-Check ist heuristisch — wenn QPR mal ein `image:`-loses Compose
  baut (nur build-context-basiert), faellt es faelschlicherweise raus. Heute
  nicht der Fall.

**Neutral:**
- Wrapper ist bash-only, keine zusaetzlichen Dependencies (curl/python3 sind auf
  dem Prod-Host eh installiert).

## Tests

`infra/scripts/tests/test_deploy_rsync.sh` deckt 7 Faelle:

1. Whitelist-Hit `/opt/qpr/apps/backend` → exit 0
2. Famora-Pfad `/opt/famora/repo` → exit 99
3. Path-Traversal `/opt/qpr/../etc` → exit 99
4. Source ohne `.git` (CI-Tarball) → exit 0 + WARNING
5. Source mit famora-origin → exit 99
6. Compose mit fremdem Image (`famora-backend:`) → exit 99
7. Compose mit `qpr-prod/`-Image → exit 0

Alle 7 gruen auf bash 3.2 (macOS) + bash 5.x (Linux).

## Lessons Learned

1. **Multi-Repo-Sessions sind die Hauptquelle fuer Path-Crossover.** Wenn ein
   Agent lokal mehrere Repos ausgecheckt hat, ist Verwechslung "wann" und nicht
   "ob". Guard-Rails am Ziel-System (nicht im Agent) sind die einzig robuste
   Antwort.

2. **Konventionen (`bitte nutze immer /opt/qpr/...`) skalieren nicht** ueber
   Agent-Wechsel hinweg. Ein bash-Wrapper mit Regex-Whitelist ist 80 Zeilen
   und schliesst die Klasse "falscher Pfad" komplett.

3. **Shared-Host = Shared-Risk.** QPR und Famora auf demselben Host zu fahren
   spart 12 EUR/Monat, kostet aber Compliance-Trennung. Mittelfristig sollte
   Famora auf einen eigenen CPX11 — bis dahin ist der Wrapper die Mitigation.

4. **Sentry-Tags > Logs.** Ein Logfile auf dem Prod-Host liest niemand. Ein
   Sentry-Alert auf `tag:deploy_guard` knallt sofort ins Slack des Builders.

5. **Compose-File-Heuristik als Backup.** Selbst wenn Origin-Check und
   Whitelist umgangen werden (z.B. weil jemand das Regex aus Versehen erweitert),
   blockt der `image: qpr-prod/`-Check immer noch einen Famora-Sync.

## Referenzen

- Wrapper: `infra/scripts/deploy-rsync.sh`
- Tests: `infra/scripts/tests/test_deploy_rsync.sh`
- CLAUDE.md → Sektion "Deploy-Safety (Spill-Pravention)"
- Vorfall-Log: intern (privater Slack-Thread #famora-incident-20260601)
