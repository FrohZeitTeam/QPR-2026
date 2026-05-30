#!/usr/bin/env bash
# Einmaliges Setup für das Off-Site-Backup auf Hetzner Storagebox.
#   - installiert restic via apt (idempotent)
#   - legt /etc/qpr + Vorlage /etc/qpr/restic.env an (chmod 600)
#   - initialisiert das restic-Repo auf der Storagebox, falls noch nicht vorhanden
#
# Voraussetzung VOR Aufruf:
#   - SSH-Key /root/.ssh/storagebox_ed25519 vorhanden
#   - In /root/.ssh/config Alias:
#       Host storagebox
#         HostName u605120.your-storagebox.de
#         User u605120
#         Port 23
#         IdentityFile /root/.ssh/storagebox_ed25519
#         IdentitiesOnly yes
#   - Storagebox-Host-Key einmal akzeptiert (ssh storagebox)
set -euo pipefail

LOG_PREFIX="[install-restic]"

if [ "$(id -u)" -ne 0 ]; then
  echo "${LOG_PREFIX} Bitte als root ausführen." >&2
  exit 1
fi

echo "${LOG_PREFIX} apt install restic"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends restic curl ca-certificates

mkdir -p /etc/qpr /var/lib/qpr-backups
chmod 750 /etc/qpr

ENV_FILE="/etc/qpr/restic.env"
if [ ! -f "${ENV_FILE}" ]; then
  echo "${LOG_PREFIX} Vorlage ${ENV_FILE} anlegen — Werte danach manuell setzen!"
  cat > "${ENV_FILE}" <<'EOF'
# /etc/qpr/restic.env — wird von infra/scripts/backup.sh geladen.
# WICHTIG: chmod 600, NICHT ins Repo committen.

# Restic-Repo (Hetzner Storagebox via SSH-Alias 'storagebox').
RESTIC_REPOSITORY=sftp:storagebox:/qpr-backup

# Repo-Verschlüsselungspasswort (langes Random-Secret!).
# Erzeugen z.B. mit:  openssl rand -base64 48
RESTIC_PASSWORD=CHANGE_ME_strong_restic_passphrase

# Healthcheck (z.B. healthchecks.io free tier). Optional.
# Erfolg pingt $BACKUP_HEALTHCHECK_URL, Fehler pingt $BACKUP_HEALTHCHECK_URL/fail.
BACKUP_HEALTHCHECK_URL=

# Optional separater Heartbeat für den monatlichen Restore-Test.
BACKUP_RESTORE_HEALTHCHECK_URL=

# Host-Label für restic-Snapshots (Wiederfinden via --host).
RESTIC_HOST=qpr-prod
EOF
  chmod 600 "${ENV_FILE}"
else
  echo "${LOG_PREFIX} ${ENV_FILE} existiert bereits — bleibt unverändert."
fi

# shellcheck disable=SC1090
set -a; . "${ENV_FILE}"; set +a

if [ "${RESTIC_PASSWORD:-CHANGE_ME_strong_restic_passphrase}" = "CHANGE_ME_strong_restic_passphrase" ]; then
  echo "${LOG_PREFIX} RESTIC_PASSWORD ist noch Default — bitte ${ENV_FILE} editieren, dann erneut ausführen." >&2
  exit 2
fi

echo "${LOG_PREFIX} prüfe restic-Repo auf Storagebox"
if restic snapshots >/dev/null 2>&1; then
  echo "${LOG_PREFIX} Repo existiert bereits — kein init nötig."
else
  echo "${LOG_PREFIX} restic init auf ${RESTIC_REPOSITORY}"
  restic init
fi

echo "${LOG_PREFIX} fertig — Cron via infra/cron/backup.crontab installieren."
