#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# rollback.sh — Schneller, lokaler Rollback des QPR-Prod-Stacks auf einen
# bereits auf diesem Host gebauten Image-SHA (oder den :previous-Anker, den
# der reguläre Deploy-Workflow vor jedem neuen Build setzt).
#
# Issue #221 — Deploy-Pipeline-Hardening
#
# Verwendung (auf dem Hetzner-Host als root):
#   /opt/qpr/infra/scripts/rollback.sh <sha-or-previous> [service ...]
#
# Beispiele:
#   rollback.sh previous                 # auf letzten :previous-Stand zurueck
#   rollback.sh 6436fe0                  # auf konkreten Git-SHA zurueck
#   rollback.sh 6436fe0 backend          # nur Backend rollbacken
#
# Voraussetzungen:
#   - docker / docker compose vorhanden
#   - Compose-Projekt liegt unter $QPR_DIR/infra/prod (Default: /root/qpr,
#     ueberschreibbar via QPR_DIR=...)
#   - Image-Tags qpr-prod/{backend,web,marketing}:<sha> existieren lokal
#     (werden vom Deploy-Workflow nach jedem erfolgreichen Build gesetzt).
#
# Hinweis: dieses Skript ist die Fallback-Variante, wenn der GitHub-Actions-
# "rollback"-Job nicht erreichbar ist (z. B. Runner-Ausfall, kein Internet).
# Es macht KEIN Image-Build und KEIN git-Checkout — nur Tag-Umbiegen + restart.
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

QPR_DIR="${QPR_DIR:-/root/qpr}"
COMPOSE_FILE="$QPR_DIR/infra/prod/docker-compose.prod.yml"
DEFAULT_SERVICES=("backend" "web" "marketing")

usage() {
  sed -n '2,28p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-1}"
}

if [[ $# -lt 1 ]]; then
  echo "FEHLER: kein Rollback-Ziel angegeben." >&2
  usage 2
fi

TARGET="$1"; shift || true
SERVICES=("$@")
if [[ ${#SERVICES[@]} -eq 0 ]]; then
  SERVICES=("${DEFAULT_SERVICES[@]}")
fi

if [[ ! -f "$COMPOSE_FILE" ]]; then
  echo "FEHLER: Compose-File nicht gefunden: $COMPOSE_FILE" >&2
  echo "        QPR_DIR='$QPR_DIR' — setze QPR_DIR=/pfad/zum/repo bei abweichender Lage." >&2
  exit 3
fi

# ── 1) Pruefen, ob die angeforderten Image-Tags lokal existieren. ─────────────
echo "→ Rollback-Ziel: $TARGET  |  Services: ${SERVICES[*]}"
MISSING=()
for svc in "${SERVICES[@]}"; do
  img="qpr-prod/${svc}:${TARGET}"
  if ! docker image inspect "$img" >/dev/null 2>&1; then
    MISSING+=("$img")
  fi
done

if [[ ${#MISSING[@]} -gt 0 ]]; then
  echo "FEHLER: folgende Images fehlen lokal — Rollback abgebrochen:" >&2
  for img in "${MISSING[@]}"; do echo "  - $img" >&2; done
  echo "" >&2
  echo "Vorhandene Tags (Auszug):" >&2
  for svc in "${SERVICES[@]}"; do
    echo "  qpr-prod/${svc}:" >&2
    docker images "qpr-prod/${svc}" --format '    {{.Tag}}' | head -10 >&2 || true
  done
  exit 4
fi

# ── 2) :latest auf das Rollback-Ziel umbiegen, damit `compose up` es zieht. ──
for svc in "${SERVICES[@]}"; do
  docker tag "qpr-prod/${svc}:${TARGET}" "qpr-prod/${svc}:latest"
  echo "✓ qpr-prod/${svc}:latest → ${TARGET}"
done

# ── 3) Container neu starten (force-recreate, damit das neue :latest gezogen wird).
echo "→ docker compose up -d --force-recreate ${SERVICES[*]}"
cd "$QPR_DIR/infra/prod"
docker compose -f "$COMPOSE_FILE" up -d --no-deps --force-recreate "${SERVICES[@]}"

# ── 4) Healthcheck (best-effort, lokal gegen den Backend-Container). ─────────
if [[ " ${SERVICES[*]} " == *" backend "* ]]; then
  echo "→ warte auf Backend-Health (max. 30s) …"
  OK=0
  for _ in $(seq 1 15); do
    if docker exec qpr_backend_prod wget -q -O- http://127.0.0.1:8000/health >/dev/null 2>&1 \
       || docker exec qpr_backend_prod curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
      OK=1; break
    fi
    sleep 2
  done
  if [[ "$OK" -eq 1 ]]; then
    echo "✓ Backend gesund nach Rollback auf $TARGET"
  else
    echo "⚠ Backend-Healthcheck nach 30s NICHT bestätigt — bitte 'docker logs qpr_backend_prod' prüfen." >&2
    exit 5
  fi
fi

echo "✓ Rollback abgeschlossen: ${SERVICES[*]} → $TARGET"
