"""Rendert die generierten PDFs zu PNG-Seiten (PyMuPDF) und aktualisiert das Manifest.

Layout: out/<artifact>/page-1.png, page-2.png, … (1-basiert).
fitz öffnet auch verschlüsselte (Wasserzeichen-)PDFs mit leerem User-Passwort.
"""

from __future__ import annotations

import json
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # ältere Paketnamen
    import fitz  # type: ignore[no-redef]


def render_pdf_to_pngs(pdf_path: Path, out_subdir: Path, dpi: int = 150) -> list[Path]:
    out_subdir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    pages: list[Path] = []
    try:
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=mat, alpha=False)
            target = out_subdir / f"page-{i}.png"
            pix.save(target)
            pages.append(target)
    finally:
        doc.close()
    return pages


def render_all(out_dir: Path, dpi: int = 150) -> None:
    """Liest manifest.json, rendert jedes ``ok``-Artefakt und schreibt pages/page_count zurück."""
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    for art in manifest:
        if art["status"] != "ok" or not art.get("pdf_path"):
            continue
        pdf_path = out_dir.parent / art["pdf_path"]
        try:
            pages = render_pdf_to_pngs(pdf_path, out_dir / art["name"], dpi=dpi)
            art["page_count"] = len(pages)
            art["pages"] = [str(p.relative_to(out_dir.parent)) for p in pages]
            # Leeres/0-Seiten-PDF ist selbst schon ein Befund (D6).
            if len(pages) == 0:
                art["status"] = "error"
                art["error"] = "0 Seiten gerendert"
        except Exception as exc:  # noqa: BLE001
            art["status"] = "error"
            art["error"] = f"Render-Fehler: {exc!r}"

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    render_all(here / "out")
    print("Rendering abgeschlossen.")
