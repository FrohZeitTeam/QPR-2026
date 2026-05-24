# claude-code-flow (RuFlo V3) — Integration für QM/UX

## Was integriert wurde

`npx claude-flow@latest init --sparc` (im isolierten Worktree getestet) erzeugt drei Dinge:

1. **`.mcp.json`** — registriert den MCP-Server `ruflo` (Swarm/Hive-Mind/Agent-Orchestrierung,
   hierarchical-mesh, bis 15 Agenten). `autoStart: false` → startet nur auf Anforderung.
   **→ Nur diese Datei wurde übernommen.** Damit stehen die Swarm-Tools in Claude Code zur Verfügung.
2. **`CLAUDE.md`** (generisch) — **bewusst NICHT übernommen.** Sie würde projektspezifische
   QPR-Instruktionen verwässern und enthält u. a. eine `Co-Authored-By`-Regel, die der
   Repo-Konvention widerspricht.
3. **`.claude-flow/`** — Laufzeitverzeichnis (Sessions/Logs/Metrics). **gitignored.**

## Wichtige Hinweise für das geteilte Repo

- `.mcp.json` liegt aktuell auf Branch `feat/qm-tooling`. **Nicht ungefragt auf `feat/qpr-mvp`
  mergen** — erst Team-Abstimmung, da der MCP-Server für ALLE gilt, die Claude Code im Repo öffnen.
- Der Sandbox-Worktree liegt unter `/tmp/qpr-cf-sandbox` (Branch `qm-claudeflow-sandbox`) und kann
  nach Abschluss entfernt werden: `git worktree remove /tmp/qpr-cf-sandbox`.

## Nutzung (Swarm für QM-Aufgaben)

```bash
npx claude-flow@latest swarm "PDF-Vision-QA: arbeite qm/pdf_qa/out/vision_worklist.json ab" \
  --max-agents 5 --parallel
# oder Queen-led:
npx claude-flow@latest hive-mind ...
```

## Ehrliche Einordnung

Für reinen QM/UX-Fan-out (Vision-Sweep, Persona-/Use-Case-Discovery) sind **native
Claude-Agenten** leichter und ohne Setup sofort verfügbar — sie liefern denselben parallelen
Fan-out. claude-flow lohnt sich, wenn ihr **persistente, koordinierte Multi-Session-Swarms**
mit gemeinsamem Memory wollt (Lead ↔ benannte Agenten via SendMessage, Q-Learning-Routing).
Der Vision-Sweep dieses ersten Laufs wurde mit nativen Agenten ausgeführt; das Swarm-Setup
steht für künftige, größere Koordinationsläufe bereit.
