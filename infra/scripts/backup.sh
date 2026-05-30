#!/usr/bin/env bash
# QPR-2026 Off-Site-Backup nach Hetzner Storagebox via restic.
#
# Sichert:
#   - Postgres-Dump des Prod-Containers (gzip-streamed)
#   - /var/lib/qpr-backups/        (lokale Dumps + Rotations-Quelle)
#   - /root/qpr/.env               (Prod-Secrets, verschlüsselt durch restic-Repo-Passwort)
#   - /var/lib/qpr-storage/        (WeasyPrint-/Upload-Dokumente, falls vorhanden)
#
# Aufruf:
#   ./backup.sh            # tag=manual
#   ./backup.sh cron       # tag=cron
#
# Voraussetzungen (s. install-restic.sh):
#   - /etc/qpr/restic.env mit RESTIC_PASSWORD und optional BACKUP_HEALTHCHECK_URL
#   - SSH-Alias "storagebox" in /root/.ssh/config (Key: /root/.ssh/storagebox_ed25519)
#   - restic >= 0.16 installiert
set -euo pipefail

TAG="${1:-manual}"
LOG_PREFIX="[backup:${TAG}]"

# Fehler-Trap: meldet Healthcheck-Fail und beendet mit Code 1.
on_error() {
  local rc=$?
  echo "${LOG_PREFIX} FEHLER (rc=${rc}) in Zeile ${BASH_LINENO[0]}" >&2
  if [ -n "${BACKUP_HEALTHCHECK_URL:-}" ]; then
    curl --silent --show-error --max-time 10 --retry 3 \
      --fail "${BACKUP_HEALTHCHECK_URL}/fail" >/dev/null 2>&1 || true
  fi
  exit "${rc}"
}
trap on_error ERR

# Restic-Env laden (RESTIC_PASSWORD, evtl. BACKUP_HEALTHCHECK_URL, Override-Repo etc.)
ENV_FILE="${QPR_RESTIC_ENV:-/etc/qpr/restic.env}"
if [ ! -f "${ENV_FILE}" ]; then
  echo "${LOG_PREFIX} Env-Datei ${ENV_FILE} fehlt — Abbruch." >&2
  exit 1
fi
# shellcheck disable=SC1090
set -a; . "${ENV_FILE}"; set +a

# Defaults nur, wenn nicht via env-Datei überschrieben.
export RESTIC_REPOSITORY="${RESTIC_REPOSITORY:-sftp:storagebox:/qpr-backup}"
: "${RESTIC_PASSWORD:?RESTIC_PASSWORD muss in ${ENV_FILE} gesetzt sein}"

BACKUP_DIR="${QPR_BACKUP_DIR:-/var/lib/qpr-backups}"
STORAGE_DIR="${QPR_STORAGE_DIR:-/var/lib/qpr-storage}"
ENV_PROD="${QPR_PROD_ENV:-/root/qpr/.env}"
PG_CONTAINER="${QPR_PG_CONTAINER:-qpr_postgres_prod}"
PG_USER="${POSTGRES_USER:-qpr}"
PG_DB="${POSTGRES_DB:-qpr}"

mkdir -p "${BACKUP_DIR}"
DUMP_FILE="${BACKUP_DIR}/pgdump-$(date +%F).sql.gz"

echo "${LOG_PREFIX} pg_dump → ${DUMP_FILE}"
docker exec "${PG_CONTAINER}" pg_dump -U "${PG_USER}" "${PG_DB}" \
  | gzip -9 > "${DUMP_FILE}"

# Backup-Quellen zusammenstellen (nur existierende Pfade).
SOURCES=( "${BACKUP_DIR}" )
[ -f "${ENV_PROD}" ]     && SOURCES+=( "${ENV_PROD}" )
[ -d "${STORAGE_DIR}" ]  && SOURCES+=( "${STORAGE_DIR}" )

echo "${LOG_PREFIX} restic backup (tag=${TAG}) → ${RESTIC_REPOSITORY}"
restic backup \
  --tag "${TAG}" \
  --host "${RESTIC_HOST:-qpr-prod}" \
  "${SOURCES[@]}"

echo "${LOG_PREFIX} restic forget + prune (Retention 7d/4w/6m)"
restic forget \
  --keep-daily 7 \
  --keep-weekly 4 \
  --keep-monthly 6 \
  --prune

# Healthcheck-Ping nur bei vollständigem Erfolg.
if [ -n "${BACKUP_HEALTHCHECK_URL:-}" ]; then
  echo "${LOG_PREFIX} Healthcheck-Ping"
  curl --silent --show-error --max-time 10 --retry 3 \
    --fail "${BACKUP_HEALTHCHECK_URL}" >/dev/null
fi

echo "${LOG_PREFIX} fertig"
