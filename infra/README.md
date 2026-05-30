# QPR-2026 — Infra-Übersicht

Dieser Ordner enthält Provisionierung und Betrieb für QPR-2026.

```
infra/
├── dev/        Compose-Stack für lokale Entwicklung
├── prod/       Compose-Stack + Reverse-Proxy-Snippets für Hetzner-Prod
├── scripts/    Off-Site-Backup (restic → Storagebox) + Setup/Restore-Test
└── cron/       Crontab-Templates für Prod
```

Für das alte, rein lokale Backup siehe `infra/prod/backup.sh` (bleibt vorerst als
Fallback bestehen). Das **Off-Site-Backup** unten ersetzt es schrittweise.

---

## Off-Site-Backup: restic → Hetzner Storagebox

Issue #222. Bisher lagen Backups nur lokal auf Prod (Hetzner CPX22,
`188.245.172.75`). Ein Plattenausfall hätte sämtliche Sicherungen mitgerissen.
Lösung: täglicher restic-Push auf die Hetzner Storagebox
`u605120@u605120.your-storagebox.de:23` plus monatlicher Restore-Smoke-Test
und Heartbeat-Monitoring.

### Bestandteile

| Datei | Zweck |
|---|---|
| `infra/scripts/install-restic.sh` | einmaliges Setup (apt, /etc/qpr, `restic init`) |
| `infra/scripts/backup.sh` | täglicher Dump + restic-Push + Retention + Heartbeat |
| `infra/scripts/backup-restore-test.sh` | monatlicher Restore-Smoke-Test |
| `infra/cron/backup.crontab` | Cron-Einträge (täglich 03:30, monatlich 04:30 am 1.) |

Gesicherte Quellen:
- Postgres-Dump aus `qpr_postgres_prod` → `/var/lib/qpr-backups/pgdump-YYYY-MM-DD.sql.gz`
- `/var/lib/qpr-backups/` (gesamter Dump-Ordner inkl. Rotation)
- `/root/qpr/.env` (Prod-Secrets — durch restic-Repo-Passwort verschlüsselt)
- `/var/lib/qpr-storage/` (WeasyPrint-/Upload-Dokumente, falls vorhanden)

Retention im Repo: `--keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune`.

### Setup-Schritte (einmalig, auf Prod als root)

1. **SSH-Key zur Storagebox**

   Key liegt bereits unter `/root/.ssh/storagebox_ed25519`. Alias in
   `/root/.ssh/config` ergänzen (falls noch nicht vorhanden):

   ```sshconfig
   Host storagebox
     HostName u605120.your-storagebox.de
     User u605120
     Port 23
     IdentityFile /root/.ssh/storagebox_ed25519
     IdentitiesOnly yes
   ```

   Host-Key einmal akzeptieren:

   ```bash
   ssh storagebox ls
   ```

2. **Heartbeat-Provider anlegen**

   Empfehlung: [healthchecks.io](https://healthchecks.io) Free Tier (20 Checks
   gratis, E-Mail-Alerts inklusive). Pro Job einen Check anlegen
   (`qpr-backup-daily`, optional `qpr-restore-test-monthly`) und die jeweilige
   Ping-URL kopieren.

3. **restic installieren + Repo initialisieren**

   ```bash
   /opt/qpr/infra/scripts/install-restic.sh
   # → meldet sich, sobald RESTIC_PASSWORD in /etc/qpr/restic.env gesetzt werden muss.
   $EDITOR /etc/qpr/restic.env    # RESTIC_PASSWORD + BACKUP_HEALTHCHECK_URL setzen
   /opt/qpr/infra/scripts/install-restic.sh    # zweiter Lauf → restic init
   ```

4. **Manueller Smoke-Test**

   ```bash
   /opt/qpr/infra/scripts/backup.sh manual
   restic -r sftp:storagebox:/qpr-backup snapshots
   ```

5. **Cron aktivieren**

   ```bash
   crontab -u root /opt/qpr/infra/cron/backup.crontab
   crontab -l       # prüfen
   ```

Hinweis: Der Commit dieses Items enthält **keinen** automatischen
Backup-Aufruf — der Orchestrator führt Schritt 3–5 erst aus, nachdem der
Storagebox-Key auf Prod liegt.

### Restore-Anleitung

Restic-Repo-Passwort und Storagebox-SSH-Zugang sind Voraussetzung.

1. **Snapshots auflisten**

   ```bash
   set -a; . /etc/qpr/restic.env; set +a
   restic snapshots --host qpr-prod
   ```

2. **Vollständiger Restore in temporäres Verzeichnis**

   ```bash
   mkdir -p /tmp/qpr-restore
   restic restore latest --host qpr-prod --target /tmp/qpr-restore
   ls /tmp/qpr-restore/var/lib/qpr-backups/
   ```

3. **Postgres aus Dump zurückspielen**

   ```bash
   DUMP=/tmp/qpr-restore/var/lib/qpr-backups/pgdump-YYYY-MM-DD.sql.gz
   gunzip -c "$DUMP" | docker exec -i qpr_postgres_prod psql -U qpr qpr
   ```

   Für saubere Resets vorher Datenbank droppen/neu anlegen — Risiko abwägen.

4. **WeasyPrint-/Upload-Dokumente zurückspielen**

   ```bash
   rsync -a /tmp/qpr-restore/var/lib/qpr-storage/ /var/lib/qpr-storage/
   ```

5. **`.env` nur bei Bedarf** — niemals blind überschreiben, sondern erst
   diffen (`diff /root/qpr/.env /tmp/qpr-restore/root/qpr/.env`).

### Monitoring

`backup.sh` und `backup-restore-test.sh` pingen am Ende
`$BACKUP_HEALTHCHECK_URL`. Bei jedem Fehler (ERR-Trap) wird stattdessen
`$BACKUP_HEALTHCHECK_URL/fail` aufgerufen, sodass healthchecks.io sofort
alarmiert. Bleibt der Daily-Ping aus, schlägt healthchecks.io nach der
konfigurierten Grace-Period an.
