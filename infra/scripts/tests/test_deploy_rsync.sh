#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# test_deploy_rsync.sh — Unit-Tests fuer infra/scripts/deploy-rsync.sh.
#
# Verhindert Regression nach dem Famora-Spill (siehe docs/deploy-safety-adr.md,
# ADR-0009). Tests laufen ohne echten rsync — der rsync-Aufruf wird ueber einen
# Stub im $PATH gemockt, der nur den Aufruf in eine Log-Datei schreibt.
#
# Lauf:  bash infra/scripts/tests/test_deploy_rsync.sh
# ──────────────────────────────────────────────────────────────────────────────
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SCRIPT="$REPO_ROOT/infra/scripts/deploy-rsync.sh"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# ── rsync-Stub ───────────────────────────────────────────────────────────────
mkdir -p "$TMP/bin"
cat > "$TMP/bin/rsync" <<EOF
#!/usr/bin/env bash
echo "rsync \$*" >> "$TMP/rsync_calls.log"
exit 0
EOF
chmod +x "$TMP/bin/rsync"
export PATH="$TMP/bin:$PATH"
export RSYNC_BIN="rsync"

# Log + Sentry deaktivieren (Tests sollen nicht ins Filesystem schreiben).
export QPR_DEPLOY_LOG="$TMP/qpr-deploy.log"
export QPR_SENTRY_ENV="$TMP/missing-sentry.env"   # bewusst nicht existent
unset SENTRY_DSN

# Confirm-Prompt abschalten (Tests laufen ohne TTY, aber sicher ist sicher).
export QPR_DEPLOY_NOCONFIRM=1

PASS=0
FAIL=0
FAILED_TESTS=()

assert() {
  local name="$1"
  local expected_exit="$2"
  local actual_exit="$3"
  local stderr_file="$4"
  local expect_pattern="${5:-}"
  if [[ "$actual_exit" -ne "$expected_exit" ]]; then
    echo "✗ $name — expected exit=$expected_exit, got=$actual_exit"
    echo "  stderr: $(tail -5 "$stderr_file" | tr '\n' '|')"
    FAIL=$((FAIL+1))
    FAILED_TESTS+=("$name")
    return
  fi
  if [[ -n "$expect_pattern" ]]; then
    if ! grep -qE "$expect_pattern" "$stderr_file"; then
      echo "✗ $name — exit ok, but stderr fehlt Pattern: $expect_pattern"
      echo "  stderr: $(tail -5 "$stderr_file")"
      FAIL=$((FAIL+1))
      FAILED_TESTS+=("$name")
      return
    fi
  fi
  echo "✓ $name"
  PASS=$((PASS+1))
}

make_qpr_source() {
  local dir="$1"
  rm -rf "$dir"
  mkdir -p "$dir/.git"
  cat > "$dir/.git/config" <<EOF
[core]
        repositoryformatversion = 0
[remote "origin"]
        url = git@github.com:FrohZeitTeam/QPR-2026.git
        fetch = +refs/heads/*:refs/remotes/origin/*
EOF
}

make_famora_source() {
  local dir="$1"
  rm -rf "$dir"
  mkdir -p "$dir/.git"
  cat > "$dir/.git/config" <<EOF
[remote "origin"]
        url = git@github.com:lucasterix/famora-backend.git
EOF
}

make_compose_qpr() {
  local dir="$1"
  cat > "$dir/docker-compose.prod.yml" <<EOF
services:
  backend:
    image: qpr-prod/backend:latest
EOF
}

make_compose_foreign() {
  local dir="$1"
  cat > "$dir/docker-compose.prod.yml" <<EOF
services:
  backend:
    image: famora-backend:latest
EOF
}

# ── Test 1: Ziel /opt/qpr/apps/backend → exit 0 ──────────────────────────────
SRC="$TMP/src_ok"
ERR="$TMP/t1.err"
make_qpr_source "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/apps/backend/" --delete 2>"$ERR"
assert "test1: Whitelist-Hit /opt/qpr/apps/backend → exit 0" 0 $? "$ERR" "OK: rsync"

# ── Test 2: Ziel /opt/famora/repo → exit 99 ──────────────────────────────────
SRC="$TMP/src2"
ERR="$TMP/t2.err"
make_qpr_source "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/famora/repo/" 2>"$ERR"
assert "test2: Famora-Pfad blockiert → exit 99" 99 $? "$ERR" "NICHT in Whitelist"

# ── Test 3: Ziel /opt/qpr/../etc → exit 99 (path-traversal) ─────────────────
SRC="$TMP/src3"
ERR="$TMP/t3.err"
make_qpr_source "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/../etc/" 2>"$ERR"
assert "test3: Path-Traversal blockiert → exit 99" 99 $? "$ERR" "Path-Traversal"

# ── Test 4: Source ohne .git → exit 0 mit WARNING ────────────────────────────
SRC="$TMP/src4_nogit"
ERR="$TMP/t4.err"
rm -rf "$SRC"
mkdir -p "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/apps/web/" 2>"$ERR"
assert "test4: Source ohne .git → exit 0 + WARNING" 0 $? "$ERR" "Origin-Check uebersprungen"

# ── Test 5: Source mit famora-origin → exit 99 ───────────────────────────────
SRC="$TMP/src5_famora"
ERR="$TMP/t5.err"
make_famora_source "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/apps/backend/" 2>"$ERR"
assert "test5: famora-origin blockiert → exit 99" 99 $? "$ERR" "nicht QPR-2026"

# ── Bonus-Test 6: Compose-File mit fremdem Image → exit 99 ───────────────────
SRC="$TMP/src6_foreign_compose"
ERR="$TMP/t6.err"
make_qpr_source "$SRC"
make_compose_foreign "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/apps/backend/" 2>"$ERR"
assert "test6: Compose mit fremdem Image → exit 99" 99 $? "$ERR" "qpr-prod/"

# ── Bonus-Test 7: Compose-File mit qpr-prod/ → exit 0 ────────────────────────
SRC="$TMP/src7_qpr_compose"
ERR="$TMP/t7.err"
make_qpr_source "$SRC"
make_compose_qpr "$SRC"
bash "$SCRIPT" "$SRC/" "/opt/qpr/apps/backend/" 2>"$ERR"
assert "test7: Compose mit qpr-prod/ → exit 0" 0 $? "$ERR" "OK: rsync"

echo ""
echo "─── Result: $PASS passed, $FAIL failed ───"
if [[ "$FAIL" -gt 0 ]]; then
  echo "Failed tests:"
  for t in "${FAILED_TESTS[@]}"; do echo "  - $t"; done
  exit 1
fi
exit 0
