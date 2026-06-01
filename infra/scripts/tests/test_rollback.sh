#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# test_rollback.sh — Smoke-Test fuer infra/scripts/rollback.sh (Issue #221).
#
# Es wird KEIN echtes Docker gestartet — `docker` + `docker compose` werden ueber
# einen Stub im $PATH gemockt, der Aufrufe loggt und vorhersagbare Exit-Codes
# zurueckgibt. Das Skript pruefen damit Pfad-Logik, Tag-Umbiegen und Fehlerfaelle.
#
# Lauf:  bash infra/scripts/tests/test_rollback.sh
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SCRIPT="$REPO_ROOT/infra/scripts/rollback.sh"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Fake QPR_DIR mit erwartetem compose-File-Pfad.
mkdir -p "$TMP/qpr/infra/prod"
echo "name: qpr-prod" > "$TMP/qpr/infra/prod/docker-compose.prod.yml"
export QPR_DIR="$TMP/qpr"

# ── Docker-Stub: schreibt Aufrufe in $TMP/calls.log und steuert Erfolg/Misserfolg
#   ueber die Datei $TMP/missing_tags (eine Zeile pro fehlendem Image).
mkdir -p "$TMP/bin"
cat > "$TMP/bin/docker" <<EOF
#!/usr/bin/env bash
echo "docker \$*" >> "$TMP/calls.log"
case "\$1 \$2" in
  "image inspect")
    img="\$3"
    if grep -qxF "\$img" "$TMP/missing_tags" 2>/dev/null; then
      exit 1
    fi
    exit 0
    ;;
  "tag "*)
    exit 0
    ;;
  "images "*)
    echo "fake-tag"
    exit 0
    ;;
  "compose -f"*|"compose "*)
    exit 0
    ;;
  "exec "*)
    # /health-Check erfolgreich
    exit 0
    ;;
esac
exit 0
EOF
chmod +x "$TMP/bin/docker"
export PATH="$TMP/bin:$PATH"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "  ✓ $*"; }

echo "── Test 1: kein Argument → Exit 2 + Usage"
set +e
"$SCRIPT" >/dev/null 2>"$TMP/err"
rc=$?
set -e
[[ "$rc" -eq 2 ]] || fail "erwarteter Exit 2, war $rc"
grep -q "kein Rollback-Ziel" "$TMP/err" || fail "Usage-Text fehlt"
pass "Usage-Pfad"

echo "── Test 2: fehlender Tag → Exit 4"
: > "$TMP/calls.log"
echo "qpr-prod/backend:deadbeef" > "$TMP/missing_tags"
set +e
"$SCRIPT" deadbeef backend >/dev/null 2>"$TMP/err"
rc=$?
set -e
[[ "$rc" -eq 4 ]] || fail "erwarteter Exit 4, war $rc (stderr: $(cat "$TMP/err"))"
grep -q "fehlen lokal" "$TMP/err" || fail "Fehlende-Tag-Meldung fehlt"
pass "Missing-Tag-Pfad bricht sauber ab"

echo "── Test 3: happy path 'previous' → tag + compose up + healthcheck"
: > "$TMP/calls.log"
: > "$TMP/missing_tags"
"$SCRIPT" previous backend web marketing >"$TMP/out" 2>&1 || fail "happy path failed: $(cat "$TMP/out")"
grep -q "qpr-prod/backend:latest → previous" "$TMP/out" || fail "Tag-Umbiegung fehlt im Output"
grep -q "compose -f .* up -d --no-deps --force-recreate backend web marketing" "$TMP/calls.log" \
  || fail "compose up wurde nicht oder falsch aufgerufen ($(cat "$TMP/calls.log"))"
grep -q "Rollback abgeschlossen" "$TMP/out" || fail "Abschlussmeldung fehlt"
pass "Happy-Path tagged + recreates + healthchecks"

echo "── Test 4: fehlendes Compose-File → Exit 3"
export QPR_DIR="$TMP/does-not-exist"
set +e
"$SCRIPT" previous >/dev/null 2>"$TMP/err"
rc=$?
set -e
[[ "$rc" -eq 3 ]] || fail "erwarteter Exit 3, war $rc"
grep -q "Compose-File nicht gefunden" "$TMP/err" || fail "Compose-Fehlertext fehlt"
pass "Fehlendes Compose-File"

echo ""
echo "ALLE TESTS GRUEN (4/4)"
