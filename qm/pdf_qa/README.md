# PDF-QA — visuelles Regressions-Gate für generierte PDFs

Erzeugt **alle** PDF-Artefakte (Readiness-Reports, ~96 Dokumentvorlagen 1a+1b inkl.
Dual-Use-Varianten, Mappe-Deckblatt/Checkliste), rendert sie zu PNG-Seiten und prüft sie
auf bekannte Defektklassen (D1–D11). Liefert `qa_report.md`/`.json` mit Severity-Gate.

## Voraussetzungen

```bash
# Backend-venv + WeasyPrint-Systembibliotheken (macOS/Homebrew):
brew install pango cairo glib   # einmalig
export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib
PY=../../apps/backend/.venv/bin/python   # via README des Backends angelegt
```

Es wird **kein** laufender Server und **kein** Login benötigt: eine In-Process-FastAPI-App
auf In-Memory-SQLite (`conftest_app.py`) seedet den Katalog und onboardet je eine 1a-/1b-Org.

## Lauf

```bash
cd qm/pdf_qa
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib $PY run_qa.py            # generieren → rendern → Worklist + vorläufiger Report
# → Vision-Agenten arbeiten out/vision_worklist.json ab und schreiben out/vision_findings.json
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib $PY run_qa.py --finalize # Vision-Befunde mergen + Gate
#   --strict : Gate failt auch bei HIGH (Default: nur CRITICAL)
#   --skip-generate : vorhandene out/ wiederverwenden
#   --dpi N : Render-Auflösung (Default 150)
```

Exit-Code ≠ 0 ⇒ Gate FAIL ⇒ vor Deploy blockieren.

## Dateien

| Datei | Zweck |
|---|---|
| `conftest_app.py` | In-Process-App + DB + Seed + Org-1a/1b (Muster: apps/backend/tests/conftest.py) |
| `fixtures.py` | Assessment + gestreute Antworten (füllt Report-Anzeigepfade) |
| `generate_samples.py` | erzeugt alle PDFs → `out/*.pdf` + `out/manifest.json` |
| `render_to_png.py` | PyMuPDF: PDF → `out/<artefakt>/page-N.png` |
| `defect_checks.py` | Defekt-Katalog D1–D11 + **deterministischer** D9-Kontrast-Check |
| `run_qa.py` | Orchestrator + Report + Gate |

`out/` ist gitignored (Artefakte, nicht committen).

## Defektklassen

CRITICAL: D1 Header-Zeichenüberlappung · D2 leeres Heading · D6 leeres/fehlerhaftes PDF.
HIGH: D3 `[?]`-Platzhalter · D4 leere KI-Vorlage · D5 Wasserzeichen-Streuung · D7 Clipping.
MEDIUM: D8 Stammdaten-Platzhalter (`IK: —`, `(einzutragen)`) · D9 Kontrast <4.5:1 · D10 TOC-Inkonsistenz.
WARN: D11 fehlendes Artefakt (z. B. `/plan.pdf`).

D9 wird zusätzlich deterministisch auf `readiness_pdf._STATUS_COLORS` berechnet (kein Vision nötig).

## Vision-Sweep (Multi-Agent)

`out/vision_worklist.json` enthält je Artefakt einen fertigen Prompt + die PNG-Pfade.
Abarbeitung wahlweise über die claude-flow/ruflo-Swarm-Tools (siehe
`qm/claude-flow-integration.md`) oder über native Claude-Agenten — beide schreiben die
gesammelten Befunde als JSON-Array nach `out/vision_findings.json`
(`[{"defect_id","severity","artifact","page","evidence_text","confidence"}]`).
