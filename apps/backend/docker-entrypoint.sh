#!/bin/sh
# Produktions-Entrypoint für das QPR-Backend.
# - Führt (idempotent) Migrationen + Katalog-Seed aus (per ENV abschaltbar).
# - Startet uvicorn mit env-gesteuertem --forwarded-allow-ips (KEIN "*", sonst
#   IP-Spoofing im Audit-Log hinter dem Reverse-Proxy).
#
# Im Dev-Compose wird dieser Entrypoint NICHT genutzt (dort überschreibt
# `command:` das CMD).
set -e

: "${QPR_FORWARDED_ALLOW_IPS:=127.0.0.1}"
: "${QPR_WORKERS:=4}"
: "${RUN_MIGRATIONS:=true}"
: "${RUN_SEED:=true}"

if [ "$RUN_MIGRATIONS" = "true" ]; then
  echo "[entrypoint] alembic upgrade head"
  alembic upgrade head
fi

if [ "$RUN_SEED" = "true" ]; then
  echo "[entrypoint] seed checklists (idempotent)"
  python -m seed.seed_checklists
  echo "[entrypoint] seed intake / Bestandsaufnahme (idempotent, nicht-fatal)"
  # Nicht-fatal: ein Fehler im additiven Intake-Seed darf den Backend-Start NIE
  # verhindern (sonst Crash-Loop → 502). Schlägt er fehl, bleibt der Intake-Inhalt
  # ggf. unvollständig, aber API + Legacy-Pfad laufen weiter.
  python -m seed.seed_intake || echo "[entrypoint] WARN: seed_intake fehlgeschlagen — Start wird fortgesetzt"
  echo "[entrypoint] seed research questions (idempotent, nicht-fatal)"
  # Ebenfalls nicht-fatal: die R&D-Research-Page ist Admin-only und nicht
  # versorgungs­kritisch — ein Fehler hier darf den API-Start nicht blockieren.
  python -m scripts.seed_research_questions || echo "[entrypoint] WARN: seed_research_questions fehlgeschlagen — Start wird fortgesetzt"
fi

echo "[entrypoint] starting uvicorn (workers=$QPR_WORKERS, forwarded-allow-ips=$QPR_FORWARDED_ALLOW_IPS)"
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers "$QPR_WORKERS" \
  --proxy-headers \
  --forwarded-allow-ips="$QPR_FORWARDED_ALLOW_IPS" \
  --timeout-graceful-shutdown 30
