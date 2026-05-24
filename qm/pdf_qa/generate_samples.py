"""Erzeugt ALLE PDF-Artefakte deterministisch und schreibt out/<artifact>.pdf + manifest.json.

Wiederverwendete Backend-Funktionen (nichts neu gebaut):
  - document_generator.list_templates / _build_context / render_pdf
  - readiness_pdf.build_report_pdf
  - pruefungsmappe_service._collect_docs / _build_cover_pdf / _build_checklist_pdf

Robustheit: jedes Artefakt in try/except → Status ``ok | error``; bekannt fehlende
Endpunkte (z. B. Maßnahmenplan /plan.pdf) werden als ``missing`` markiert, ohne zu crashen.

Wasserzeichen: Primär-Artefakte werden OHNE Wasserzeichen erzeugt (klare Inhaltsprüfung).
Für Vorlagen MIT Dual-Use-Varianten wird die Variante zusätzlich MIT Wasserzeichen
gerendert — genau dort (Aushang A3, wm_scale=2.0) trat das Streu-Artefakt D5 auf.
fitz kann verschlüsselte PDFs mit leerem User-Passwort rendern (vgl. render_preview_page_png).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# conftest_app ZUERST: legt apps/backend auf sys.path (Side-Effect beim Import).
from conftest_app import OrgFixture, build_environment  # noqa: E402,I001
from fixtures import create_assessment_with_answers  # noqa: E402

from sqlalchemy.orm import Session  # noqa: E402

from app.repositories.organization_repository import get_organization_by_id  # noqa: E402
from app.services import document_generator as dg  # noqa: E402
from app.services import pruefungsmappe_service as mappe  # noqa: E402
from app.services import readiness_pdf  # noqa: E402


@dataclass
class Artifact:
    name: str            # eindeutiger Slug inkl. Prüfteil, z. B. "1a__hygieneplan"
    kind: str            # "template" | "readiness" | "mappe_cover" | "mappe_toc"
    pruefteil: str
    status: str          # "ok" | "error" | "missing"
    pdf_path: str | None = None
    watermark: bool = False
    classification: str | None = None
    error: str | None = None
    page_count: int | None = None
    pages: list[str] = field(default_factory=list)


def _write(out_dir: Path, slug: str, pdf: bytes) -> str:
    p = out_dir / f"{slug}.pdf"
    p.write_bytes(pdf)
    return str(p.relative_to(out_dir.parent))


def _gen_for_pruefteil(db: Session, org: OrgFixture, out_dir: Path) -> list[Artifact]:
    arts: list[Artifact] = []
    pt = org.pruefteil
    org_obj = get_organization_by_id(db, org.org_id)

    # ── Readiness-Report ──────────────────────────────────────────────────────
    slug = f"{pt}__readiness_report"
    try:
        assessment_id = create_assessment_with_answers(
            db, org_id=org.org_id, pruefteil=pt, user_id=org.user_id
        )
        pdf = readiness_pdf.build_report_pdf(db, org.org_id, assessment_id)
        arts.append(Artifact(slug, "readiness", pt, "ok", _write(out_dir, slug, pdf)))
    except Exception as exc:  # noqa: BLE001
        arts.append(Artifact(slug, "readiness", pt, "error", error=repr(exc)))

    # ── Mappe: Deckblatt + Inhaltsverzeichnis / Checkliste ────────────────────
    try:
        docs = mappe._collect_docs(db, org.org_id, None)
        cover = mappe._build_cover_pdf(org_obj.name, pt, docs, None, org=org_obj)
        toc = mappe._build_checklist_pdf(pt, docs)
        arts.append(Artifact(f"{pt}__mappe_deckblatt", "mappe_cover", pt, "ok",
                             _write(out_dir, f"{pt}__mappe_deckblatt", cover)))
        arts.append(Artifact(f"{pt}__mappe_checkliste", "mappe_toc", pt, "ok",
                             _write(out_dir, f"{pt}__mappe_checkliste", toc)))
    except Exception as exc:  # noqa: BLE001
        arts.append(Artifact(f"{pt}__mappe", "mappe_cover", pt, "error", error=repr(exc)))

    # ── Dokumentvorlagen (prüfteil-gefiltert) + Varianten ─────────────────────
    for tdef in dg.list_templates(pt):
        # Standard-Variante (A4-Mappe), ohne Wasserzeichen
        slug = f"{pt}__{tdef.id}"
        try:
            ctx = dg._build_context(org_obj, tdef, extra={}, variant=tdef.variant(None))
            pdf = dg.render_pdf(tdef, ctx, watermark=False)
            arts.append(Artifact(slug, "template", pt, "ok",
                                 _write(out_dir, slug, pdf), classification=tdef.classification))
        except Exception as exc:  # noqa: BLE001
            arts.append(Artifact(slug, "template", pt, "error",
                                 classification=tdef.classification, error=repr(exc)))

        # Dual-Use-Varianten → MIT Wasserzeichen rendern (D5-Streuung sichtbar machen)
        for v in tdef.variants:
            vslug = f"{pt}__{tdef.id}__{v.key}"
            try:
                vctx = dg._build_context(org_obj, tdef, extra={}, variant=v)
                vpdf = dg.render_pdf(tdef, vctx, watermark=True)
                arts.append(Artifact(vslug, "template", pt, "ok",
                                     _write(out_dir, vslug, vpdf), watermark=True,
                                     classification=tdef.classification))
            except Exception as exc:  # noqa: BLE001
                arts.append(Artifact(vslug, "template", pt, "error",
                                     watermark=True, classification=tdef.classification, error=repr(exc)))
    return arts


def generate_all(out_dir: Path, pruefteile: tuple[str, ...] = ("1a", "1b")) -> list[Artifact]:
    out_dir.mkdir(parents=True, exist_ok=True)
    db, orgs = build_environment()

    artifacts: list[Artifact] = []
    for pt in pruefteile:
        artifacts.extend(_gen_for_pruefteil(db, orgs[pt], out_dir))

    # Bekannt fehlend: Maßnahmenplan-PDF (/plan.pdf → 404). Als WARN melden, nicht crashen.
    artifacts.append(Artifact("plan_pdf", "readiness", "-", "missing",
                             error="/plan.pdf nicht implementiert (404) — Maßnahmenplan-Export fehlt"))

    manifest = [asdict(a) for a in artifacts]
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    db.close()
    return artifacts


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    arts = generate_all(here / "out")
    ok = sum(a.status == "ok" for a in arts)
    err = sum(a.status == "error" for a in arts)
    miss = sum(a.status == "missing" for a in arts)
    print(f"Artefakte: {len(arts)} (ok {ok} / error {err} / missing {miss})")
    for a in arts:
        if a.status != "ok":
            print(f"  [{a.status}] {a.name}: {a.error}")
