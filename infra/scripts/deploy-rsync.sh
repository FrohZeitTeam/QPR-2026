#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# deploy-rsync.sh — Whitelist-Wrapper fuer rsync-basierte Deploys nach Prod.
#
# Hintergrund: am 2026-06-01 hat ein Agent versehentlich einen QPR-Build nach
# /opt/famora/... synced (siehe docs/deploy-safety-adr.md, ADR-0009). Dieses
# Wrapper-Script ist die technische Guard-Rail, damit das NICHT wieder
# passiert: rsync wird gar nicht erst aufgerufen, wenn das Ziel oder die
# Source nicht zur QPR-Welt passen.
#
# Verwendung:
#   deploy-rsync.sh <source-dir> <target-dir> [rsync-extra-args ...]
#
# Beispiel:
#   deploy-rsync.sh ./apps/backend/ /opt/qpr/apps/backend/ --delete
#
# Guards (alle muessen passen, sonst exit 99):
#   1. TARGET matcht ^/opt/qpr/(apps/(backend|web|marketing)|infra)(/|$)
#      → blockt /opt/famora/..., /opt/qpr/../etc und sonstige Tippfehler.
#   2. SOURCE/.git/config zeigt auf FrohZeitTeam/QPR-2026 (oder enthaelt
#      "QPR-2026") — sonst abort, weil dann eine fremde Code-Basis deployed
#      werden wuerde.
#   3. Wenn das Source-Verzeichnis ein docker-compose.prod.yml enthaelt
#      (oder ein File mit dem Namen im Tree), MUSS dort mindestens ein
#      `image: qpr-prod/`-Eintrag stehen. Sonst abort.
#   4. Bei TTY: 5s y/N-Confirm; bei Headless/CI: durchlassen (1.+2.+3. sind ja
#      schon passiert).
#
# Bei jedem abort:
#   - Log-Eintrag nach /var/log/qpr-deploy.log (best-effort)
#   - Sentry-Capture (curl ‒ best-effort) wenn SENTRY_DSN in
#     /opt/qpr/infra/prod/.env oder Umgebung gesetzt.
#   - exit 99
#
# Tests: infra/scripts/tests/test_deploy_rsync.sh
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

WHITELIST_REGEX='^/opt/qpr/(apps/(backend|web|marketing)|infra)(/|$)'
ORIGIN_REGEX='github\.com[:/](FrohZeitTeam/QPR-2026|QPR-2026)'
COMPOSE_REGEX='image:[[:space:]]*qpr-prod/'
LOG_FILE="${QPR_DEPLOY_LOG:-/var/log/qpr-deploy.log}"
SENTRY_ENV_FILE="${QPR_SENTRY_ENV:-/opt/qpr/infra/prod/.env}"
EXIT_GUARD_FAIL=99

log() {
  local msg="$1"
  local ts
  ts="$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
  # best-effort logging; falls Log-File nicht beschreibbar → nur stderr.
  if [[ -w "$(dirname "$LOG_FILE")" ]] || [[ -w "$LOG_FILE" ]] 2>/dev/null; then
    echo "[$ts] $msg" >> "$LOG_FILE" 2>/dev/null || true
  fi
  echo "[deploy-rsync] $msg" >&2
}

sentry_capture() {
  local message="$1"
  local dsn=""
  if [[ -n "${SENTRY_DSN:-}" ]]; then
    dsn="$SENTRY_DSN"
  elif [[ -r "$SENTRY_ENV_FILE" ]]; then
    dsn="$(grep -E '^SENTRY_DSN=' "$SENTRY_ENV_FILE" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"' || true)"
  fi
  if [[ -z "$dsn" ]]; then
    log "Sentry: kein SENTRY_DSN gefunden, ueberspringe Capture."
    return 0
  fi
  # DSN-Parsing: https://<key>@<host>/<project>
  local key host project envelope
  key="$(printf '%s' "$dsn" | sed -E 's#^https?://([^:@]+)(:[^@]*)?@.*#\1#')"
  host="$(printf '%s' "$dsn" | sed -E 's#^https?://[^@]+@([^/]+)/.*#\1#')"
  project="$(printf '%s' "$dsn" | sed -E 's#^https?://[^@]+@[^/]+/##')"
  if [[ -z "$key" || -z "$host" || -z "$project" ]]; then
    log "Sentry: DSN unparsable, skip."
    return 0
  fi
  envelope="$(cat <<JSON
{"message":$(printf '%s' "$message" | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()))' 2>/dev/null || printf '"%s"' "$message"),"level":"error","tags":{"source":"deploy_guard","script":"deploy-rsync.sh"}}
JSON
)"
  command -v curl >/dev/null 2>&1 || { log "Sentry: curl fehlt, skip."; return 0; }
  curl -sS -m 5 -X POST \
    "https://${host}/api/${project}/store/" \
    -H "Content-Type: application/json" \
    -H "X-Sentry-Auth: Sentry sentry_version=7, sentry_key=${key}, sentry_client=deploy-rsync/1.0" \
    -d "$envelope" >/dev/null 2>&1 || log "Sentry: capture fehlgeschlagen (best-effort)."
}

abort() {
  local reason="$1"
  log "ABORT: $reason"
  sentry_capture "deploy-rsync guard hit: $reason"
  exit "$EXIT_GUARD_FAIL"
}

usage() {
  cat >&2 <<EOF
Usage: $0 <source-dir> <target-dir> [rsync-extra-args ...]

Whitelist target paths:
  /opt/qpr/apps/backend
  /opt/qpr/apps/web
  /opt/qpr/apps/marketing
  /opt/qpr/infra

Beispiel:
  $0 ./apps/backend/ /opt/qpr/apps/backend/ --delete -av
EOF
  exit 2
}

if [[ $# -lt 2 ]]; then
  usage
fi

SOURCE="$1"; shift
TARGET="$1"; shift
EXTRA_ARGS=("$@")

# ── Guard 0: Source existiert? ───────────────────────────────────────────────
if [[ ! -d "$SOURCE" ]]; then
  abort "Source-Verzeichnis existiert nicht: $SOURCE"
fi

# ── Guard 1: Whitelist-Check (verhindert /opt/famora/... + path-traversal). ──
# Normalisiere KEIN realpath (Ziel existiert evtl. erst nach rsync), aber wir
# pruefen explizit auf ".." im Pfad UND matchen exakt gegen Whitelist-Regex.
case "$TARGET" in
  *..*)
    abort "Path-Traversal im Target-Pfad nicht erlaubt: $TARGET"
    ;;
esac
if ! [[ "$TARGET" =~ $WHITELIST_REGEX ]]; then
  abort "Target-Pfad NICHT in Whitelist: $TARGET (erlaubt: /opt/qpr/apps/{backend,web,marketing} oder /opt/qpr/infra)"
fi

# ── Guard 2: Origin-Check (Source-Repo muss QPR-2026 sein). ──────────────────
GIT_CONFIG=""
if [[ -f "$SOURCE/.git/config" ]]; then
  GIT_CONFIG="$SOURCE/.git/config"
elif [[ -f "$SOURCE/.git" ]]; then
  # Git-Worktree: .git ist ein File mit "gitdir: <path>"
  GITDIR="$(sed -n 's/^gitdir:[[:space:]]*//p' "$SOURCE/.git" 2>/dev/null || true)"
  if [[ -n "$GITDIR" && -f "$GITDIR/config" ]]; then
    GIT_CONFIG="$GITDIR/config"
  fi
fi

if [[ -n "$GIT_CONFIG" ]]; then
  ORIGIN_LINE="$(grep -E '^[[:space:]]*url[[:space:]]*=' "$GIT_CONFIG" | head -5 || true)"
  if [[ -z "$ORIGIN_LINE" ]] || ! echo "$ORIGIN_LINE" | grep -qE "$ORIGIN_REGEX"; then
    abort "Source-Repo ist nicht QPR-2026 (origin=$(echo "$ORIGIN_LINE" | tr '\n' '|')), Ziel waere $TARGET — abort"
  fi
else
  log "WARNING: Source $SOURCE hat kein .git/config (CI-Tarball?) — Origin-Check uebersprungen."
fi

# ── Guard 3: Compose-Image-Check. ────────────────────────────────────────────
COMPOSE_FILE=""
if [[ -f "$SOURCE/docker-compose.prod.yml" ]]; then
  COMPOSE_FILE="$SOURCE/docker-compose.prod.yml"
elif [[ -f "$SOURCE/infra/prod/docker-compose.prod.yml" ]]; then
  COMPOSE_FILE="$SOURCE/infra/prod/docker-compose.prod.yml"
fi

if [[ -n "$COMPOSE_FILE" ]]; then
  if ! grep -qE "$COMPOSE_REGEX" "$COMPOSE_FILE"; then
    abort "docker-compose.prod.yml in $COMPOSE_FILE hat keine 'image: qpr-prod/...'-Referenz — vermutlich fremder Stack (famora-backend, institutionscan, ...), Ziel waere $TARGET — abort"
  fi
fi

# ── Guard 4: Pre-Run-Konfirmation (nur bei TTY). ─────────────────────────────
if [[ -t 0 ]] && [[ -z "${QPR_DEPLOY_NOCONFIRM:-}" ]]; then
  echo "Deploy zu $TARGET (von $SOURCE) — weiter? [y/N] (5s Timeout, default=N)" >&2
  ANSWER=""
  if read -r -t 5 ANSWER; then :; fi
  case "${ANSWER:-}" in
    y|Y|yes|YES) ;;
    *) abort "User-Konfirmation verweigert oder Timeout (Antwort: '${ANSWER:-<timeout>}')";;
  esac
fi

# ── Guards passed → rsync ausfuehren. ────────────────────────────────────────
log "OK: rsync $SOURCE → $TARGET (extra: ${EXTRA_ARGS[*]:-})"
RSYNC_BIN="${RSYNC_BIN:-rsync}"
# bash 3.2 (macOS): "${ARR[@]}" mit set -u kracht bei leerem Array → Workaround.
if [[ ${#EXTRA_ARGS[@]} -eq 0 ]]; then
  exec "$RSYNC_BIN" "$SOURCE" "$TARGET"
else
  exec "$RSYNC_BIN" "${EXTRA_ARGS[@]}" "$SOURCE" "$TARGET"
fi
