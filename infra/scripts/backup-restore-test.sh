#!/usr/bin/env bash
# QPR-2026 Restore-Test (monatlich): restored den jüngsten Snapshot mit Tag
# "cron" oder "manual" in ein temporäres Verzeichnis und prüft den
# Postgres-Dump auf Integrität (gzip + pg_dump-Marker).
#
# Schreibt KEIN echtes pg_restore — der Smoke-Test ist passiv.
set -euo pipefail

LOG_PREFIX="[restore-test]"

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

ENV_FILE="${QPR_RESTIC_ENV:-/etc/qpr/restic.env}"
if [ ! -f "${ENV_FILE}" ]; then
  echo "${LOG_PREFIX} Env-Datei ${ENV_FILE} fehlt — Abbruch." >&2
  exit 1
fi
# shellcheck disable=SC1090
set -a; . "${ENV_FILE}"; set +a

export RESTIC_REPOSITORY="${RESTIC_REPOSITORY:-sftp:storagebox:/qpr-backup}"
: "${RESTIC_PASSWORD:?RESTIC_PASSWORD muss in ${ENV_FILE} gesetzt sein}"

BACKUP_DIR="${QPR_BACKUP_DIR:-/var/lib/qpr-backups}"
WORK_DIR="$(mktemp -d -t qpr-restore-test.XXXXXX)"
cleanup() { rm -rf "${WORK_DIR}"; }
trap 'cleanup; on_error' ERR
trap cleanup EXIT

echo "${LOG_PREFIX} Restore (latest, host=${RESTIC_HOST:-qpr-prod}) → ${WORK_DIR}"
restic restore latest \
  --host "${RESTIC_HOST:-qpr-prod}" \
  --target "${WORK_DIR}"

# Neuesten pgdump-*.sql.gz im Restore finden (Backup spiegelt $BACKUP_DIR).
DUMP_GLOB="${WORK_DIR}${BACKUP_DIR}/pgdump-*.sql.gz"
# shellcheck disable=SC2086
DUMP_FILE="$(ls -1t ${DUMP_GLOB} 2>/dev/null | head -n1 || true)"
if [ -z "${DUMP_FILE}" ] || [ ! -f "${DUMP_FILE}" ]; then
  echo "${LOG_PREFIX} Kein pgdump-*.sql.gz im Restore gefunden (${DUMP_GLOB})" >&2
  exit 2
fi

echo "${LOG_PREFIX} Integritäts-Check: ${DUMP_FILE}"
gzip -t "${DUMP_FILE}"

# pg_dump-Plaintext beginnt typischerweise mit "-- PostgreSQL database dump".
if ! gunzip -c "${DUMP_FILE}" | head -n 5 | grep -q "PostgreSQL database dump"; then
  echo "${LOG_PREFIX} pg_dump-Header nicht gefunden — Dump verdächtig." >&2
  exit 3
fi

DUMP_BYTES="$(stat -c%s "${DUMP_FILE}" 2>/dev/null || stat -f%z "${DUMP_FILE}")"
echo "${LOG_PREFIX} OK — Dump ${DUMP_FILE} (${DUMP_BYTES} Bytes) wirkt valide"

if [ -n "${BACKUP_HEALTHCHECK_URL:-}" ] && [ -n "${BACKUP_RESTORE_HEALTHCHECK_URL:-}" ]; then
  echo "${LOG_PREFIX} Healthcheck-Ping (restore)"
  curl --silent --show-error --max-time 10 --retry 3 \
    --fail "${BACKUP_RESTORE_HEALTHCHECK_URL}" >/dev/null
fi

echo "${LOG_PREFIX} fertig"
