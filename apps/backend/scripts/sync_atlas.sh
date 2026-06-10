#!/bin/bash
# Atlas-Snapshot-Sync: zieht den aktuellen qm-research-Stand in apps/backend/atlas/
#
# Voraussetzung: qm-research-Repo lokal geklont unter $QM_RESEARCH_PATH
# Default: /tmp/qm-research (Dev-Setup)
#
# Verwendung:
#   bash apps/backend/scripts/sync_atlas.sh                    # Default-Pfad
#   QM_RESEARCH_PATH=~/code/qm-research bash sync_atlas.sh    # Custom-Pfad
#
# Nach Sync: VERSION-Datei prüfen, Tests laufen lassen, commiten.

set -euo pipefail

QM_RESEARCH_PATH="${QM_RESEARCH_PATH:-/tmp/qm-research}"
TARGET_DIR="apps/backend/atlas"

if [[ ! -d "$QM_RESEARCH_PATH" ]]; then
    echo "FEHLER: qm-research nicht gefunden unter $QM_RESEARCH_PATH" >&2
    echo "Tipp: git clone git@github.com:lucasterix/qm-research.git $QM_RESEARCH_PATH" >&2
    exit 1
fi

if [[ ! -d "$TARGET_DIR" ]]; then
    echo "FEHLER: Target-Dir $TARGET_DIR nicht gefunden — bist du im QPR-2026-Repo-Root?" >&2
    exit 1
fi

# Aktuellen qm-research-Stand
cd "$QM_RESEARCH_PATH"
COMMIT=$(git rev-parse HEAD)
SHORT=$(git rev-parse --short HEAD)
DATE=$(date +%Y-%m-%d)
cd - >/dev/null

echo "Sync von qm-research @ $SHORT ($DATE) → $TARGET_DIR"

# Säubern + neu kopieren
rm -rf "$TARGET_DIR/pflichten" "$TARGET_DIR/scope"
cp -r "$QM_RESEARCH_PATH/pflichten" "$TARGET_DIR/"
cp -r "$QM_RESEARCH_PATH/scope" "$TARGET_DIR/"

# Atlas-Template-File-Infrastructure: rsync der Templates aus qm-research/templates/
# nach apps/backend/atlas/templates/. Lokale Beispiel-Templates bleiben drin
# (no --delete), damit dieser Sync-Pfad nicht aus Versehen die Demo killt,
# solange qm-research/templates noch im Aufbau ist. Sobald qm-research/templates
# autoritative Quelle ist, --delete aktivieren.
if [[ -d "$QM_RESEARCH_PATH/templates" ]]; then
    mkdir -p "$TARGET_DIR/templates"
    rsync -av --exclude '.git*' --exclude '__pycache__' \
        "$QM_RESEARCH_PATH/templates/" "$TARGET_DIR/templates/" \
        | tail -5
    TCOUNT=$(find "$TARGET_DIR/templates" -type f \
        \( -name '*.html' -o -name '*.pdf' -o -name '*.docx' \) | wc -l | tr -d ' ')
    echo "✓ Templates-Sync: $TCOUNT Vorlage(n) im Atlas-Snapshot"
else
    echo "(i) qm-research/templates/ existiert nicht — Templates-Sync uebersprungen"
    TCOUNT=$(find "$TARGET_DIR/templates" -type f \
        \( -name '*.html' -o -name '*.pdf' -o -name '*.docx' \) 2>/dev/null | wc -l | tr -d ' ')
fi

# ADRs übernehmen (nur die für Backend relevanten)
for adr in 0001-md-qpr-2026-als-anker 0004-onboarding-modell-2.0; do
    src="$QM_RESEARCH_PATH/entscheidungen/${adr}.md"
    [[ -f "$src" ]] && cp "$src" "$TARGET_DIR/ADR-$(echo $adr | tr '[:lower:]' '[:upper:]' | sed 's/-.*//')-${adr#*-}.md"
done
# Saubere Namen erzwingen
[[ -f "$TARGET_DIR/ADR-0001-MD-QPR-2026-ALS-ANKER.md" ]] && mv "$TARGET_DIR/ADR-0001-MD-QPR-2026-ALS-ANKER.md" "$TARGET_DIR/ADR-0001-PIVOT.md"
[[ -f "$TARGET_DIR/ADR-0004-ONBOARDING-MODELL-2.0.md" ]] && mv "$TARGET_DIR/ADR-0004-ONBOARDING-MODELL-2.0.md" "$TARGET_DIR/ADR-0004-ONBOARDING.md"

# Zählungen
PCOUNT=$(find "$TARGET_DIR/pflichten" -name "*.yaml" ! -name "_index.yaml" | wc -l | tr -d ' ')
MASTER=$(grep -L "alias_of:" $(find "$TARGET_DIR/pflichten" -name "*.yaml" ! -name "_index.yaml") 2>/dev/null | wc -l | tr -d ' ')
ALIASES=$((PCOUNT - MASTER))
# Schema-Version aus dem gespiegelten Schema ableiten (vorher fälschlich 0.2.0 hartkodiert)
SCHEMA_VERSION=$(grep -o '#v[0-9.]*' "$TARGET_DIR/pflichten/_schema.json" | head -1 | sed 's/^#v//')

# VERSION-Datei aktualisieren
cat > "$TARGET_DIR/VERSION" <<EOF
qm-research-snapshot
commit: $COMMIT
date: $DATE
source: https://github.com/lucasterix/qm-research
pflichten_count: $PCOUNT
master_pflichten: $MASTER
aliase: $ALIASES
templates_count: ${TCOUNT:-0}
schema_version: ${SCHEMA_VERSION:-unbekannt}
profil_vocabulary_version: 0.1.0
EOF

echo "✓ Sync fertig: $PCOUNT Pflichten ($MASTER Master + $ALIASES Aliase)"
echo "→ git diff $TARGET_DIR/VERSION  — neuen Stand prüfen"
echo "→ pytest tests/atlas/             — Integration verifizieren"
echo "→ commit + push wenn alles grün"
