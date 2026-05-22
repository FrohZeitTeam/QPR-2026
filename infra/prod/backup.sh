#!/bin/sh
# Backup des QPR-Prod-Stacks: Postgres-Dump + Dokument-Storage (verschlüsselt
# at-rest, falls STORAGE_ENCRYPTION_KEY gesetzt).
#
# Cron (täglich 03:30, 14 Tage Aufbewahrung via find unten):
#   30 3 * * *  cd /opt/qpr/infra/prod && ./backup.sh >> /var/log/qpr-backup.log 2>&1
set -e

BACKUP_DIR="${QPR_BACKUP_DIR:-/var/backups/qpr}"
STAMP="$(date +%Y%m%d-%H%M%S)"
RETENTION_DAYS="${QPR_BACKUP_RETENTION_DAYS:-14}"
mkdir -p "$BACKUP_DIR"

# .env laden (POSTGRES_USER/DB)
if [ -f .env ]; then . ./.env; fi

echo "[backup] pg_dump → $BACKUP_DIR/db-$STAMP.sql.gz"
docker exec qpr_postgres_prod pg_dump -U "${POSTGRES_USER:-qpr}" "${POSTGRES_DB:-qpr}" \
  | gzip > "$BACKUP_DIR/db-$STAMP.sql.gz"

echo "[backup] Dokument-Storage → $BACKUP_DIR/storage-$STAMP.tar.gz"
docker run --rm \
  -v qpr_prod_docstore:/data:ro \
  -v "$BACKUP_DIR":/backup \
  alpine sh -c "tar czf /backup/storage-$STAMP.tar.gz -C /data ."

echo "[backup] alte Backups (> $RETENTION_DAYS Tage) entfernen"
find "$BACKUP_DIR" -name 'db-*.sql.gz'      -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR" -name 'storage-*.tar.gz' -mtime +"$RETENTION_DAYS" -delete

echo "[backup] fertig: $STAMP"
