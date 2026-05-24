# QM/UX-Team — Operating Model

Werkzeuge & Artefakte des Qualitätsmanagement-/UX-Teams für QPR-2026. Liegt bewusst unter
einem eigenen Top-Level (`qm/`), um nicht mit dem Feature-Code der parallelen Dev-Teams zu
kollidieren. Arbeit erfolgt auf Branch `feat/qm-tooling` (kleine PRs), **nicht** direkt auf
`feat/qpr-mvp`.

## Bausteine

| Baustein | Ort | Zweck |
|---|---|---|
| **Visuelle PDF-QA** | [`pdf_qa/`](pdf_qa/) | Erzeugt alle PDF-Artefakte → PNG → Defekt-Check D1–D11, Multi-Agent-Vision-Sweep, Gate-Report. Wiederholbares Regressions-Gate vor Deploy. |
| **claude-flow-Integration** | [`claude-flow-integration.md`](claude-flow-integration.md) | Swarm-Orchestrierung via `.mcp.json` (ruflo MCP). Für künftige koordinierte Multi-Agent-Läufe. |
| **Persona-Testbetrieb** | [`../docs/persona-tests/`](../docs/persona-tests/) | 11 Runden HEART-Metriken + Befunde (bestehend). |
| **Untapped Use-Cases** | [`../docs/persona-tests/_use-cases-untapped.md`](../docs/persona-tests/_use-cases-untapped.md) | Runde 12: 5 neue Zielgruppen-Segmente + Priorisierung. |

## Wiederkehrender QA-Lauf (vor Deploy)

```bash
cd qm/pdf_qa
export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib
PY=../../apps/backend/.venv/bin/python
$PY run_qa.py                     # 1. generieren → rendern → Worklist + deterministische Checks
$PY _make_batches.py              # 2. Worklist in Vision-Batches V1..V6 teilen
#   → Vision-Agenten (claude-flow-Swarm ODER native Agenten) arbeiten out/batches/V*.json ab
#     und schreiben out/vision_findings_V*.json
$PY run_qa.py --finalize          # 3. Befunde mergen → out/qa_report.md + Gate (Exit-Code)
```

## Koordination mit den Dev-Teams

- Befunde liefern, **nicht** fremden Feature-Code editieren. PDF-Defekt-Fixes (z. B. der D7-Overflow
  im `massnahmen_evaluierungsbogen`, das fehlende `/plan.pdf`) sind Dev-Aufgaben.
- Jeder Report trägt Commit-SHA + Zeitstempel (siehe Report-Kopf).
