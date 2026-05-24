"""PDF-QA-Runner: generieren → rendern → deterministische Checks → Vision-Worklist → Report.

Ablauf (Default):
  1. Alle PDF-Artefakte erzeugen (generate_samples.generate_all)
  2. Seiten zu PNG rendern (render_to_png.render_all)
  3. Deterministischer Kontrast-Check D9 (defect_checks)
  4. Vision-Worklist schreiben (out/vision_worklist.json) — wird von den Vision-Agenten abgearbeitet
  5. Vorläufigen qa_report.md/.json schreiben

Finalisierung (separat, nachdem die Vision-Agenten out/vision_findings.json geschrieben haben):
  python run_qa.py --finalize [--strict]
  → mergt Vision-Befunde, schreibt finalen Report, Exit-Code != 0 bei CRITICAL (--strict: auch HIGH).

Voraussetzungen: apps/backend/.venv aktiv, DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"

# Legt apps/backend auf sys.path + chdir (Side-Effect), für alle Flows inkl. --finalize.
import conftest_app  # noqa: E402,F401


def _git_rev() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=HERE, text=True
        ).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _load_manifest() -> list[dict]:
    return json.loads((OUT / "manifest.json").read_text())


def _build_worklist(manifest: list[dict]) -> list[dict]:
    from defect_checks import vision_prompt

    work = []
    for art in manifest:
        if art["status"] == "ok" and art.get("pages"):
            work.append({
                "artifact": art["name"],
                "pruefteil": art["pruefteil"],
                "watermark": art.get("watermark", False),
                "pages": art["pages"],
                "prompt": vision_prompt(art["name"], art["pages"], art.get("watermark", False)),
            })
    return work


def _collect_findings(manifest: list[dict], include_vision: bool) -> list[dict]:
    from defect_checks import check_status_color_contrast

    findings: list[dict] = []
    # D11: fehlende / fehlerhafte Artefakte
    for art in manifest:
        if art["status"] == "missing":
            findings.append({"defect_id": "D11", "severity": "WARN", "artifact": art["name"],
                             "evidence_text": art.get("error", "fehlt"), "confidence": 1.0,
                             "source": "harness"})
        elif art["status"] == "error":
            findings.append({"defect_id": "D6", "severity": "CRITICAL", "artifact": art["name"],
                             "evidence_text": f"Erzeugung/Render fehlgeschlagen: {art.get('error')}",
                             "confidence": 1.0, "source": "harness"})
    # D9: deterministischer Kontrast-Check
    findings.extend(check_status_color_contrast())
    # Vision-Befunde (optional)
    if include_vision and (OUT / "vision_findings.json").exists():
        findings.extend(json.loads((OUT / "vision_findings.json").read_text()))
    return findings


def _write_report(manifest: list[dict], findings: list[dict], strict: bool) -> int:
    from defect_checks import DEFECT_CATALOG, SEVERITY_ORDER

    findings.sort(key=lambda f: SEVERITY_ORDER.get(f["severity"], 9))
    counts = {s: sum(f["severity"] == s for f in findings) for s in SEVERITY_ORDER}
    n_ok = sum(a["status"] == "ok" for a in manifest)
    n_err = sum(a["status"] == "error" for a in manifest)
    n_miss = sum(a["status"] == "missing" for a in manifest)

    gate_fail = counts["CRITICAL"] > 0 or (strict and counts["HIGH"] > 0)
    gate = "FAIL" if gate_fail else "PASS"

    lines = [
        "# PDF-QA-Report — QPR-2026",
        f"Datum: {datetime.now(timezone.utc).isoformat(timespec='seconds')} · "
        f"Commit: {_git_rev()} · Artefakte: {len(manifest)} (ok {n_ok} / error {n_err} / missing {n_miss})",
        f"**Gate: {gate}** "
        f"(CRITICAL {counts['CRITICAL']} / HIGH {counts['HIGH']} / "
        f"MEDIUM {counts['MEDIUM']} / WARN {counts['WARN']})",
        "",
        "## Befunde",
    ]
    if not findings:
        lines.append("_Keine Befunde._")
    for f in findings:
        title = DEFECT_CATALOG.get(f["defect_id"], (f["defect_id"], f["severity"], ""))[0]
        page = f" · Seite {f['page']}" if f.get("page") else ""
        src = f.get("source", "vision")
        lines.append(
            f"### [{f['severity']}] {f['defect_id']} {title} — {f['artifact']}{page}\n"
            f"- {f.get('evidence_text','')}\n"
            f"- Quelle: {src} · Confidence: {f.get('confidence','?')}"
        )

    lines += ["", "## Artefakt-Manifest", "| Artefakt | Prüfteil | Seiten | Status |", "|---|---|---|---|"]
    for a in manifest:
        lines.append(f"| {a['name']} | {a['pruefteil']} | {a.get('page_count','-')} | {a['status']} |")

    (OUT / "qa_report.md").write_text("\n".join(lines) + "\n")
    (OUT / "qa_report.json").write_text(json.dumps(
        {"gate": gate, "counts": counts, "findings": findings}, indent=2, ensure_ascii=False))
    print(f"Report: {OUT/'qa_report.md'} — Gate {gate}")
    return 1 if gate_fail else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--skip-generate", action="store_true", help="vorhandene out/ wiederverwenden")
    ap.add_argument("--finalize", action="store_true", help="Vision-Befunde mergen + Gate erzwingen")
    ap.add_argument("--strict", action="store_true", help="Gate failt auch bei HIGH")
    args = ap.parse_args(argv)

    if args.finalize:
        manifest = _load_manifest()
        findings = _collect_findings(manifest, include_vision=True)
        return _write_report(manifest, findings, args.strict)

    if not args.skip_generate:
        from generate_samples import generate_all
        from render_to_png import render_all

        arts = generate_all(OUT)
        print(f"Generiert: {len(arts)} Artefakte")
        render_all(OUT, dpi=args.dpi)
        print(f"Gerendert @ {args.dpi} dpi")

    manifest = _load_manifest()
    worklist = _build_worklist(manifest)
    (OUT / "vision_worklist.json").write_text(json.dumps(worklist, indent=2, ensure_ascii=False))
    print(f"Vision-Worklist: {len(worklist)} Artefakte → {OUT/'vision_worklist.json'}")

    findings = _collect_findings(manifest, include_vision=False)
    _write_report(manifest, findings, args.strict)
    print("Vorläufiger Report geschrieben. Vision-Agenten ausführen, dann: python run_qa.py --finalize")
    return 0


if __name__ == "__main__":
    sys.exit(main())
