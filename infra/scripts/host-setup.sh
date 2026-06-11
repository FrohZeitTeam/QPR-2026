#!/usr/bin/env bash
# Host-Setup (idempotent) — läuft bei jedem Deploy auf dem Prod-Host (R15).
#
# Erledigt die drei Schritte, die bisher manuelles SSH brauchten:
#   1) nginx: fehlende App-Locations ergänzen (/import, /cockpit, /admin,
#      /mappe-share, /upload → qpr_web; /static/ → qpr_backend). Ohne sie
#      landen App-Routen auf der Astro-Marketing-404 (R15-Befund: Sidebar
#      „Bestand importieren" → 404, Branding-Logo-404).
#   2) Crontab: Auto-Pilot-Scheduler täglich 07:30 (cron_wrap-Marker fürs
#      Monitoring — siehe infra/prod/README.md §Auto-Pilot-Scheduler).
#   3) .env: SMTP_FROM_NAME Rebrand QPR-2026 → QM-Cockpit (nur wenn noch der
#      alte Default drin steht — eigene Werte bleiben unangetastet).
#
# Jeder Schritt prüft erst, ob er nötig ist — Doppel-Läufe sind harmlos.
# nginx wird NUR nach erfolgreichem `nginx -t` neu geladen; bei Fehlschlag
# bricht das Skript ab (Deploy-Step rot), nginx läuft mit alter Config weiter.
set -euo pipefail

QPR_DIR=/opt/qpr
[ -d "$QPR_DIR" ] || QPR_DIR=/root/qpr

# ── 1) nginx-Locations ───────────────────────────────────────────────────────
# WICHTIG: Backups NIE in sites-enabled/ ablegen — nginx lädt dort *alles*,
# eine Kopie erzeugt "duplicate upstream" und bricht nginx -t (Deploy-Vorfall
# 2026-06-11). Backups liegen in $NGINX_BAK_DIR; verirrte Alt-Backups werden
# beim Start dorthin weggeräumt.
NGINX_BAK_DIR=/var/backups/qpr-nginx
mkdir -p "$NGINX_BAK_DIR"

CONF=$(grep -ls "qpr_web" /etc/nginx/sites-enabled/* 2>/dev/null | grep -v '\.bak' | head -1 || true)
if [ -n "$CONF" ]; then
  REAL=$(readlink -f "$CONF")

  # Heilung: frühere fehlplatzierte Backups aus den nginx-Verzeichnissen holen.
  MOVED=0
  for d in "$(dirname "$CONF")" "$(dirname "$REAL")"; do
    for f in "$d"/*.bak-host-setup-*; do
      [ -e "$f" ] || continue
      mv "$f" "$NGINX_BAK_DIR/"
      echo "[host-setup] nginx: verirrtes Backup $(basename "$f") → $NGINX_BAK_DIR verschoben"
      MOVED=$((MOVED+1))
    done
  done

  CHANGED=0
  add_loc() { # $1=Pfad  $2=Upstream
    if ! grep -qE "location[[:space:]]+$1[[:space:]{/]" "$REAL"; then
      if [ "$CHANGED" = 0 ]; then
        cp "$REAL" "$NGINX_BAK_DIR/$(basename "$REAL").bak-host-setup-$(date +%Y%m%d-%H%M%S)"
      fi
      # Vor dem ERSTEN Catch-all "location / {" einfügen (Marketing-Fallback).
      sed -i "0,/^\([[:space:]]*\)location \/ {/s//\1location $(printf '%s' "$1" | sed 's#/#\\/#g') { proxy_pass http:\/\/$2; }\n\n\1location \/ {/" "$REAL"
      echo "[host-setup] nginx: location $1 → $2 ergänzt"
      CHANGED=1
    fi
  }

  add_loc "/import"      qpr_web
  add_loc "/cockpit"     qpr_web
  add_loc "/admin"       qpr_web
  add_loc "/mappe-share" qpr_web
  add_loc "/upload"      qpr_web
  add_loc "/static/"     qpr_backend

  # Verifizieren, dass die kritischen Locations jetzt wirklich da sind —
  # falls das Insert-Pattern die Live-Formatierung nicht traf, LAUT warnen.
  for loc in "/import" "/static/"; do
    if ! grep -qE "location[[:space:]]+${loc}[[:space:]{/]?" "$REAL"; then
      echo "[host-setup] ⚠ location $loc fehlt weiterhin in $REAL — bitte manuell ergänzen (Vorlage: infra/prod/nginx/qpr-app.conf.example)"
    fi
  done

  # IMMER testen + graceful reloaden: die Datei kann aus einem früheren Lauf
  # neuer sein als die geladene Config (z. B. Insert ohne Reload nach Bak-Fehler).
  if nginx -t; then
    systemctl reload nginx
    echo "[host-setup] nginx getestet + neu geladen (geändert: $CHANGED, Backups weggeräumt: $MOVED)"
  else
    echo "[host-setup] ✗ nginx -t fehlgeschlagen — KEIN Reload (Backup in $NGINX_BAK_DIR)"
    exit 1
  fi
else
  echo "[host-setup] ⚠ kein qpr_web-vhost in /etc/nginx/sites-enabled gefunden — nginx übersprungen"
fi

# ── 2) Crontab: Auto-Pilot-Scheduler 07:30 ──────────────────────────────────
if ! crontab -l 2>/dev/null | grep -q "auto_pilot.scheduler"; then
  (
    crontab -l 2>/dev/null
    echo "30 7 * * *  cd $QPR_DIR/infra/prod && ./cron_wrap.sh auto_pilot docker exec qpr_backend_prod python -m app.services.auto_pilot.scheduler >> /var/log/qpr-cron.log 2>&1"
  ) | crontab -
  echo "[host-setup] Crontab: Auto-Pilot-Scheduler (07:30) installiert"
else
  echo "[host-setup] Crontab: Auto-Pilot-Scheduler bereits vorhanden"
fi

# ── 3) .env: SMTP_FROM_NAME Rebrand ──────────────────────────────────────────
ENVF="$QPR_DIR/infra/prod/.env"
if [ -f "$ENVF" ]; then
  if grep -q '^SMTP_FROM_NAME=QPR-2026$' "$ENVF"; then
    sed -i 's/^SMTP_FROM_NAME=QPR-2026$/SMTP_FROM_NAME=QM-Cockpit/' "$ENVF"
    echo "[host-setup] .env: SMTP_FROM_NAME → QM-Cockpit (greift mit dem Container-Neustart dieses Deploys)"
  elif ! grep -q '^SMTP_FROM_NAME=' "$ENVF"; then
    echo 'SMTP_FROM_NAME=QM-Cockpit' >> "$ENVF"
    echo "[host-setup] .env: SMTP_FROM_NAME=QM-Cockpit ergänzt"
  else
    echo "[host-setup] .env: SMTP_FROM_NAME individuell gesetzt — unangetastet"
  fi
else
  echo "[host-setup] ⚠ $ENVF nicht gefunden — Env-Schritt übersprungen"
fi

echo "[host-setup] fertig"
