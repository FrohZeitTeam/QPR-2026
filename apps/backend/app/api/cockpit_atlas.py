"""Atlas-Cockpit-Endpunkte (Issues #247 + #248 + #249 + #250).

GET  /api/cockpit/atlas/relevante-pflichten — N1-Filter-Output für die aktive Org
POST /api/cockpit/atlas/inferenz-run        — Triggert N2-Engine und schreibt Status
GET  /api/cockpit/atlas/score               — Compliance-Score (#249)
GET  /api/cockpit/atlas/calendar            — Auto-generierter Mahn-Kalender (#250)

Alle Endpunkte sind strikt org-scoped: die org_id stammt IMMER aus dem
CurrentContext (Cookie-Session), NIE aus Body/Query. Damit kein Cross-Tenant-Leak.
"""
from __future__ import annotations

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.atlas import AtlasFilter
from app.atlas.inference import InferenceEngine
from app.atlas.loader import TemplateInfo
from app.core.auth import CurrentContext, require_admin, require_role
from app.db.session import get_db
from app.models.user import User
from app.repositories import org_pflicht_status_repository as status_repo
from app.schemas.cockpit_atlas import (
    GeneratorVorlageRead,
    AbhaengigkeitenRead, CalendarEntryOut, ComplianceScore, CrossRefRead,
    GeltungsbereichRead, InferenzRunResult, InferenzTraceRead,
    InferenzTraceWennFeld, MdQprAspektRead, NachweisRead,
    OverrideRequest, PflichtDetailRead, PflichtInhaltRead, PflichtMitStatus,
    QuelleRead, SanktionRead, StatusHistoryEntry, TemplateRead,
)
from app.schemas.profil_wizard import (
    ProfilFelderRead, ProfilFelderUpdate, ProfilFelderUpdateResult,
)
from app.services.calendar_generator import generate_calendar_for_org
from app.services.compliance_score import calculate_org_score
from app.services.inferenz_service import (
    run_inference_for_org, run_inference_safe,
)
from app.services.org_profil_builder import build_org_profil_from_db
from app.services.profil_wizard_service import (
    apply_profil_update, build_profil_read,
)

router = APIRouter(prefix="/api/cockpit/atlas", tags=["cockpit-atlas"])

# Wer darf den Atlas sehen / Inferenz triggern?
# Heute: Inhaber + QMB. PDL/MA bekommen das nicht (Verantwortlich-Verteilung
# kommt erst über Aufgaben-Routing, nicht über Listen-Sichtbarkeit).
_ATLAS_READ_ROLES = ("inhaber", "qmb")
_ATLAS_WRITE_ROLES = ("inhaber", "qmb")


def _get_atlas_repo(request: Request):
    """Holt app.state.atlas_repo oder wirft 503."""
    repo = getattr(request.app.state, "atlas_repo", None)
    if repo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Atlas wird noch geladen oder ist nicht konfiguriert",
        )
    return repo


class AtlasStandRead(BaseModel):
    """Vertrauenssignal (UI/UX-Plan F10): Stand + Freigabe-Status des Atlas.

    Seit der Sammelfreigabe 06/2026 ersetzt diese Zeile den fruehren
    Review-Disclaimer: kundensichtbar ist nur Datum, Umfang und dass der
    Kanon juristisch geprueft ist.
    """

    snapshot_date: str | None = None
    pflichten_gesamt: int
    freigegeben: int
    juristisch_geprueft: bool


@router.get("/stand", response_model=AtlasStandRead)
def get_atlas_stand(
    request: Request,
    ctx: CurrentContext = Depends(require_role("inhaber", "qmb")),
):
    repo = _get_atlas_repo(request)
    meta = getattr(repo, "version_meta", {}) or {}
    stats = repo.reife_stats() if hasattr(repo, "reife_stats") else {}
    gesamt = int(stats.get("gesamt") or 0) or int(meta.get("master_pflichten") or 0)
    freigegeben = int(stats.get("freigegeben") or 0)
    return AtlasStandRead(
        snapshot_date=meta.get("date"),
        pflichten_gesamt=gesamt,
        freigegeben=freigegeben,
        # "juristisch geprueft" nur behaupten, wenn der Kanon vollstaendig
        # freigegeben ist — sonst waere die Zeile selbst Schein-Compliance.
        juristisch_geprueft=gesamt > 0 and freigegeben == gesamt,
    )



@router.get("/relevante-pflichten", response_model=list[PflichtMitStatus])
def get_relevante_pflichten(
    request: Request,
    nur_md: bool = Query(
        default=False,
        description=(
            "Issue #279 — wenn True, werden nur Pflichten geliefert, die einen "
            "md_qpr_aspekt.betrifft-Eintrag haben (= sind im MD-Prüf-Set). "
            "Dient dem 30-Tage-MD-Sprint-Onboarding-Pfad."
        ),
    ),
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
    db: Session = Depends(get_db),
) -> list[PflichtMitStatus]:
    """Liefert die Liste der für die aktive Org relevanten Pflichten (N1-Filter)
    inkl. bereits in der DB gespeicherter Status (falls Inferenz schon lief).

    Mit ?nur_md=true wird zusätzlich auf Pflichten gefiltert, deren
    md_qpr_aspekt.betrifft-Liste nicht leer ist — das ist die Teilmenge,
    die der MD bei der QPR-2026-Prüfung tatsächlich sehen will.
    """
    atlas_repo = _get_atlas_repo(request)

    profil = build_org_profil_from_db(db, ctx.org_id)
    filt = AtlasFilter(atlas_repo)
    relevante = filt.relevante_pflichten(profil)

    if nur_md:
        # md_qpr_aspekt liegt im model_extra (Pflicht.model_config = extra='allow').
        # Wir filtern tolerant: Dict muss da sein UND betrifft-Liste muss
        # mind. einen Eintrag haben. Pruefteil-only ohne betrifft reicht NICHT,
        # weil das in der Praxis nur Hinweis-Metadaten sind, kein echter
        # MD-Pruefpunkt.
        filtered: list = []
        for fp in relevante:
            extras = fp.pflicht.model_extra or {}
            md = extras.get("md_qpr_aspekt") or {}
            if md.get("betrifft"):
                filtered.append(fp)
        relevante = filtered

    # Bereits gespeicherte Status für DIESE Org laden (Lookup-Tabelle)
    status_rows = status_repo.get_by_org(db, ctx.org_id)
    status_by_pflicht = {s.pflicht_id: s for s in status_rows}

    out: list[PflichtMitStatus] = []
    for fp in relevante:
        s = status_by_pflicht.get(fp.pflicht.id)
        # Inferenz-Begründung nur ausliefern wenn der aktuelle Status auch
        # tatsächlich aus der Inferenz stammt — bei manuellem Override würde
        # die alte Begründung sonst falsch wirken.
        begruendung = (
            s.notiz if s is not None and s.status_quelle == "inferenz" else None
        )
        out.append(PflichtMitStatus(
            id=fp.pflicht.id,
            titel=fp.pflicht.titel,
            kategorie=fp.pflicht.kategorie,
            status=s.status if s is not None else None,
            status_quelle=s.status_quelle if s is not None else None,
            naechste_pruefung=s.naechste_pruefung if s is not None else None,
            profil_unvollstaendig=fp.profil_unvollstaendig,
            tier=atlas_repo.get_tier(fp.pflicht.id),
            inferenz_begruendung=begruendung,
            # Rollen-Filter-Sicht (Issue #261). Pydantic default_factory
            # schützt vor None-Listen aus älteren YAMLs.
            verantwortlich=list(fp.pflicht.pflicht.verantwortlich or []),
        ))
    return out


@router.post("/inferenz-run", response_model=InferenzRunResult)
def post_inferenz_run(
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> InferenzRunResult:
    """Triggert die Inferenz-Engine (N2) für die aktive Org.

    Schreibt Status-Vorschläge in org_pflicht_status via bulk_upsert. Bestehende
    User-Overrides bleiben unangetastet (ADR 0004 Grundprinzip 2).

    Refactoring: Die eigentliche Logik liegt in ``inferenz_service`` — derselbe
    Hook wird nach PUT /profil und beim Onboarding aufgerufen.
    """
    atlas_repo = _get_atlas_repo(request)
    result = run_inference_for_org(
        db,
        ctx.org_id,
        atlas_repo,
        user_id=ctx.user.id,
        grund="Atlas-Inferenz-Lauf (manuell)",
    )
    return InferenzRunResult(**result)


# ─── Issue #259: User-Override + History ─────────────────────────────────────


@router.post("/status", response_model=PflichtMitStatus)
def post_status_override(
    payload: OverrideRequest,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> PflichtMitStatus:
    """User-Override des Pflicht-Status (ADR 0004 Grundprinzip 2).

    Validiert pflicht_id gegen den geladenen Atlas (422 bei unbekannt). Schreibt
    Override-Marker (ueberschrieben_durch, ueberschrieben_am) und History-Zeile.
    Quelle wird hart auf 'manuell' gesetzt — auch wenn der Status danach zufällig
    derselbe ist wie der Inferenz-Vorschlag.

    Org-Scope kommt IMMER aus ctx.org_id, nie aus dem Body — kein Cross-Tenant-Risiko.
    """
    atlas_repo = _get_atlas_repo(request)

    if atlas_repo.get(payload.pflicht_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Pflicht-ID '{payload.pflicht_id}' ist im Atlas unbekannt",
        )

    row = status_repo.override(
        db,
        org_id=ctx.org_id,
        pflicht_id=payload.pflicht_id,
        status=payload.status,
        user_id=ctx.user.id,
        grund=payload.grund,
    )
    db.commit()
    db.refresh(row)

    pflicht = atlas_repo.get(payload.pflicht_id)
    # Begründung NICHT mitgeben — der aktuelle Status kommt jetzt vom User,
    # nicht von der Inferenz. UI rendert „manuell" statt „auto".
    return PflichtMitStatus(
        id=pflicht.id,
        titel=pflicht.titel,
        kategorie=pflicht.kategorie,
        status=row.status,
        status_quelle=row.status_quelle,
        naechste_pruefung=row.naechste_pruefung,
        profil_unvollstaendig=False,
        tier=atlas_repo.get_tier(pflicht.id),
        inferenz_begruendung=None,
        # Konsistent zur List-Sicht — sonst würde der Frontend-Inplace-Update
        # nach einem Override die Rollen-Liste leeren und der Rollen-Filter
        # versteckt die Pflicht plötzlich.
        verantwortlich=list(pflicht.pflicht.verantwortlich or []),
    )


@router.get(
    "/status/{pflicht_id}/history",
    response_model=list[StatusHistoryEntry],
)
def get_status_history(
    pflicht_id: str,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
    db: Session = Depends(get_db),
) -> list[StatusHistoryEntry]:
    """Liefert die chronologische History (jüngste zuerst) eines Status.

    Strikt org-scoped: liefert nur Einträge der aktiven Org. Eine fremde Pflicht-ID
    aus einer fremden Org würde mit einer leeren Liste antworten — kein 404, das
    würde nur unnötig Tenant-Existenz leaken.

    geaendert_durch wird zur E-Mail aufgelöst (lesbarer Audit-Trail). Bei
    inzwischen gelöschten Usern ist das Feld None (ON DELETE SET NULL).
    """
    _get_atlas_repo(request)  # 503-Wache (konsistent mit anderen Endpunkten)

    rows = status_repo.get_history(db, ctx.org_id, pflicht_id)

    # User-IDs in einem Sweep zu Emails resolven — vermeidet N+1.
    user_ids = {r.geaendert_durch for r in rows if r.geaendert_durch is not None}
    email_by_id: dict[int, str] = {}
    if user_ids:
        for u in db.query(User).filter(User.id.in_(user_ids)).all():
            email_by_id[u.id] = u.email

    return [
        StatusHistoryEntry(
            id=r.id,
            alt_status=r.alt_status,
            alt_status_quelle=r.alt_status_quelle,
            neu_status=r.neu_status,
            neu_status_quelle=r.neu_status_quelle,
            geaendert_durch=(
                email_by_id.get(r.geaendert_durch)
                if r.geaendert_durch is not None else None
            ),
            grund=r.grund,
            geaendert_am=r.geaendert_am,
        )
        for r in rows
    ]


# ─── Issue #258: Pflicht-Detail-View ────────────────────────────────────────


# Atlas-Template-File-Infrastructure: MIME-Map fuer die download-Endpoint-Response.
# DOCX bewusst als octet-stream — Word akzeptiert das, und einige Proxys reissen
# den exakten ms-officedocument-Subtype kaputt. PDF / HTML wie ueblich.
_TEMPLATE_MIME: dict[str, str] = {
    "html": "text/html; charset=utf-8",
    "pdf": "application/pdf",
    "docx": "application/octet-stream",
}


def _template_download_url(t: TemplateInfo) -> str:
    """URL fuer das Frontend — relativ, kein Host-Praefix (Cookie-Auth).

    Wir benutzen den ``pflicht_id``/``kind``-Pfad statt einer opaque ID, weil
    das Stable ist (Dateiname kann sich aendern; die Pflicht-ID und der
    semantische Kind ist die Vertrags-Schnittstelle).
    """
    return f"/api/cockpit/atlas/template/{t.pflicht_id}/{t.kind}"


def _resolve_cross_ref(atlas_repo, ref_id: str) -> CrossRefRead:
    """Löst eine Pflicht-ID zu {id, titel} auf — graceful bei kaputten Verweisen.

    Defekte Cross-Refs (z.B. Tippfehler im YAML oder gelöschte Pflicht) liefern
    titel='[unbekannt]', kein Crash. UI zeigt sie weiterhin, der Klick führt
    aber nirgendwohin sinnvoll — das Tagging '[unbekannt]' macht das transparent.
    """
    other = atlas_repo.get(ref_id)
    return CrossRefRead(id=ref_id, titel=other.titel if other is not None else "[unbekannt]")


@router.get("/pflicht/{pflicht_id}", response_model=PflichtDetailRead)
def get_pflicht_detail(
    pflicht_id: str,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
    db: Session = Depends(get_db),
) -> PflichtDetailRead:
    """Volle Atlas-Sicht einer Pflicht (Issue #258).

    Liefert Quelle, Sanktion, Cross-Refs (resolved), Verantwortlich, Nachweis
    etc. PLUS den aktuellen Org-Status (org-scoped via ctx.org_id, niemals
    aus Path-Param).

    Fehler:
        503 — Atlas-Repo noch nicht geladen (Boot-Race oder ATLAS_PATH fehlt)
        404 — Atlas-Repo da, aber pflicht_id unbekannt
    """
    atlas_repo = _get_atlas_repo(request)
    pflicht = atlas_repo.get(pflicht_id)
    if pflicht is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pflicht-ID '{pflicht_id}' nicht im Atlas gefunden",
        )

    # Atlas-Felder einsammeln (Pflicht.model_config = extra='allow', daher
    # liegen sanktion/recherche_notiz/abhaengigkeiten/md_qpr_aspekt/tags im
    # model_extra-Dict — wir greifen tolerant zu).
    extras = pflicht.model_extra or {}

    sanktion_dict = extras.get("sanktion")
    sanktion_obj = SanktionRead(**sanktion_dict) if sanktion_dict else None

    abh_dict = extras.get("abhaengigkeiten") or {}
    abhaengigkeiten = AbhaengigkeitenRead(
        setzt_voraus=[
            _resolve_cross_ref(atlas_repo, rid)
            for rid in (abh_dict.get("setzt_voraus") or [])
        ],
        ersetzt=[
            _resolve_cross_ref(atlas_repo, rid)
            for rid in (abh_dict.get("ersetzt") or [])
        ],
    )

    md_dict = extras.get("md_qpr_aspekt") or None
    md_qpr_aspekt = (
        MdQprAspektRead(
            betrifft=md_dict.get("betrifft") or [],
            pruefteil=md_dict.get("pruefteil") or [],
        )
        if md_dict and (md_dict.get("betrifft") or md_dict.get("pruefteil"))
        else None
    )

    # cross_refs ist im Pflicht-Modell als deklariertes (optionales) Feld,
    # nicht in model_extra — fallback auf [] bei None.
    cross_refs = [
        _resolve_cross_ref(atlas_repo, rid)
        for rid in (pflicht.cross_refs or [])
    ]

    # Status-Anreicherung — get(...) ist org-scoped via ctx.org_id, kein Leak.
    s = status_repo.get(db, ctx.org_id, pflicht_id)
    if s is not None:
        begruendung = s.notiz if s.status_quelle == "inferenz" else None
        # ueberschrieben_durch → Email auflösen (User kann inzwischen
        # gelöscht sein → ON DELETE SET NULL → None tolerieren).
        # Issue #223 — wir greifen über die ``user_override``-Relationship
        # statt einer manuellen db.query(User)-Suche. Für die Detail-Sicht
        # ist das nur ein lazy-Load (kein N+1), aber die Konvention macht es
        # konsistent mit dem List-Pfad (selectinload-Sweep).
        ueberschrieben_email: str | None = None
        if s.ueberschrieben_durch is not None:
            u = s.user_override
            if u is not None:
                ueberschrieben_email = u.email
        status_value = s.status
        status_quelle_value = s.status_quelle
        naechste_pruefung_value = s.naechste_pruefung
    else:
        begruendung = None
        ueberschrieben_email = None
        status_value = None
        status_quelle_value = None
        naechste_pruefung_value = None

    # Pflicht-Block normalisieren (Enum → str für JSON-Serialisierung)
    pflicht_inhalt = PflichtInhaltRead(
        art=pflicht.pflicht.art.value if hasattr(pflicht.pflicht.art, "value") else str(pflicht.pflicht.art),
        beschreibung=pflicht.pflicht.beschreibung,
        verantwortlich=pflicht.pflicht.verantwortlich,
        frequenz=pflicht.pflicht.frequenz,
        erste_faelligkeit=pflicht.pflicht.erste_faelligkeit,
        nachweis=(
            NachweisRead(**pflicht.pflicht.nachweis) if pflicht.pflicht.nachweis else None
        ),
    )

    # Atlas-Template-File-Infrastructure: zusaetzliche Sektion "templates".
    # Leere Liste wenn keine Vorlage gepflegt — UI rendert dann den
    # "Vorlagen werden gepflegt …"-Hinweis. ``getattr`` damit aeltere
    # Repos ohne den Index (z.B. aus Mock-Tests) nicht crashen.
    raw_templates = (
        getattr(atlas_repo, "templates_for_pflicht", lambda _x: [])(pflicht.id)
    )
    template_reads = [
        TemplateRead(
            kind=t.kind,
            format=t.format,
            titel=t.titel,
            download_url=_template_download_url(t),
            last_review=t.last_review,
        )
        for t in raw_templates
    ]

    # A7 (atlas_template_map): kuratierte Generator-Vorlagen + Beschaffungs-
    # Hinweis. Nur Vorlagen anbieten, die fuer den Pruefteil der Org existieren
    # (1b-Orgs sehen 1b-Vorlagen, keine rein klinischen 1a-Blanko-Bogen).
    from app.models.organization import Organization
    from app.services import atlas_template_map
    from app.services.document_generator import get_template as dg_get_template
    from app.services.document_generator import list_templates as dg_list_templates

    org_row = db.get(Organization, ctx.org_id)
    org_pruefteil = getattr(org_row, "pruefteil", None) or "1a"
    verfuegbare_keys = {t.id for t in dg_list_templates(org_pruefteil)}
    generator_vorlagen = []
    for key in atlas_template_map.generator_template_ids_for(pflicht.id):
        if key not in verfuegbare_keys:
            continue
        tdef = dg_get_template(key)
        if tdef is None:
            continue
        generator_vorlagen.append(
            GeneratorVorlageRead(template_key=key, titel=tdef.title)
        )
    vorlagen_hinweis = atlas_template_map.beschaffung_for(pflicht.id)

    # Radar Stufe 1: Verifikations-Datum (kein Verdikt) aus dem Atlas-Extra.
    _validierung = extras.get("validierung") or {}
    verifiziert_am = _validierung.get("datum")
    if verifiziert_am is not None and not isinstance(verifiziert_am, str):
        verifiziert_am = str(verifiziert_am)

    return PflichtDetailRead(
        id=pflicht.id,
        titel=pflicht.titel,
        kategorie=pflicht.kategorie,
        tier=atlas_repo.get_tier(pflicht.id),
        tags=list(extras.get("tags") or []),
        quelle=QuelleRead(**pflicht.quelle.model_dump()),
        pflicht=pflicht_inhalt,
        sanktion=sanktion_obj,
        geltungsbereich=GeltungsbereichRead(
            # leistung/rechtsform sind im Quell-Modell optional → für die
            # API-Response zu leeren Listen normalisieren (UI braucht keine
            # null-Branches).
            **{
                **pflicht.geltungsbereich.model_dump(),
                "leistung": pflicht.geltungsbereich.leistung or [],
                "rechtsform": pflicht.geltungsbereich.rechtsform or [],
            }
        ),
        cross_refs=cross_refs,
        abhaengigkeiten=abhaengigkeiten,
        md_qpr_aspekt=md_qpr_aspekt,
        recherche_notiz=extras.get("recherche_notiz"),
        readiness_qb_refs=[
            str(r) for r in (extras.get("readiness_qb_refs") or [])
        ],
        status=status_value,
        status_quelle=status_quelle_value,
        naechste_pruefung=naechste_pruefung_value,
        ueberschrieben_durch_email=ueberschrieben_email,
        inferenz_begruendung=begruendung,
        templates=template_reads,
        verifiziert_am=verifiziert_am,
        generator_vorlagen=generator_vorlagen,
        vorlagen_hinweis=vorlagen_hinweis,
    )


# ─── Sprint 3: Inferenz-Trace (Admin-Debug-Modus) ───────────────────────────


@router.get(
    "/pflicht/{pflicht_id}/inferenz-trace",
    response_model=InferenzTraceRead,
)
def get_inferenz_trace(
    pflicht_id: str,
    request: Request,
    ctx: CurrentContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> InferenzTraceRead:
    """Admin-Debug: zeigt, WIE die Inferenz-Engine zu ihrer Empfehlung kam.

    Liefert pro wenn-Feld der gematchten Regel den Profil-Wert, den
    Vergleichs-Operator und den im Atlas hinterlegten Wert. Zusaetzlich
    werden Profil-Felder gelistet, die fuer eine sichere Bewertung fehlen.

    Strikt ``require_admin`` (R&D-Whitelist) — nicht rollen-basiert: das ist
    ein Diagnose-Tool, kein Org-Feature. Die Auswertung laeuft trotzdem
    gegen die org_id aus ``ctx`` (die Org des eingeloggten Admins) — kein
    Cross-Tenant-Path-Param.
    """
    atlas_repo = _get_atlas_repo(request)
    pflicht = atlas_repo.get(pflicht_id)
    if pflicht is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pflicht-ID '{pflicht_id}' nicht im Atlas gefunden",
        )

    profil = build_org_profil_from_db(db, ctx.org_id)
    engine = InferenceEngine()
    trace = engine.evaluate_single(pflicht, profil, trace=True)
    # trace ist hier IMMER ein dict (trace=True), aber Type-Narrow fuer mypy.
    assert isinstance(trace, dict)

    return InferenzTraceRead(
        pflicht_id=trace["pflicht_id"],
        status_vorschlag=trace["status_vorschlag"],
        begruendung=trace["begruendung"],
        matched_rule_index=trace["matched_rule_index"],
        matched_wenn_fields=[
            InferenzTraceWennFeld(**f) for f in trace["matched_wenn_fields"]
        ],
        profil_unvollstaendig_felder=trace["profil_unvollstaendig_felder"],
    )


# ─── Atlas-Template-File-Infrastructure: Template-Download ──────────────────


@router.get("/template/{pflicht_id}/{kind}")
def download_template(
    pflicht_id: str,
    kind: str,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
) -> FileResponse:
    """Streamt ein Atlas-Template (HTML/PDF/DOCX) als Datei-Antwort.

    Auth-Gate: Inhaber + QMB (wie Atlas-Lesen). Org-Scope ist *nicht* relevant —
    Templates sind globale Vorlagen, nicht org-spezifische Daten. Die org_id
    aus ctx loggen wir trotzdem nicht hier, weil Audit auf Storage-Ebene
    laeuft (Issue #258-Konvention).

    Fehler:
        503 — Atlas-Repo noch nicht geladen.
        404 — Pflicht ohne Templates ODER kind unbekannt fuer diese Pflicht.
              (Wir leaken kein "Pflicht existiert"/"existiert nicht" Unter-
              schied — der Detail-Endpoint hat das schon getan.)
    """
    atlas_repo = _get_atlas_repo(request)

    if not hasattr(atlas_repo, "templates_for_pflicht"):
        # Defensive: aelteres Repo ohne Templates-Index.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Keine Vorlage gefunden",
        )

    templates = atlas_repo.templates_for_pflicht(pflicht_id)
    match: TemplateInfo | None = next(
        (t for t in templates if t.kind == kind.lower()), None,
    )
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Keine Vorlage '{kind}' fuer Pflicht '{pflicht_id}' verfuegbar"
            ),
        )

    if not match.datei_pfad.exists():
        # Boot-Index zeigt auf eine Datei, die zur Laufzeit nicht (mehr) da
        # ist. Sollte nicht passieren ausserhalb von Test-Setups, aber wir
        # rendern 503 statt 500, damit ein laufender Sync-Vorgang fuer den
        # User als "nochmal versuchen" lesbar bleibt.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vorlage wird gerade aktualisiert — bitte erneut versuchen",
        )

    media_type = _TEMPLATE_MIME.get(match.format, "application/octet-stream")
    return FileResponse(
        path=match.datei_pfad,
        media_type=media_type,
        filename=match.dateiname,
    )


# ─── Issue #249: Compliance-Score ────────────────────────────────────────────

@router.get("/score", response_model=ComplianceScore)
def get_compliance_score(
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
    db: Session = Depends(get_db),
) -> ComplianceScore:
    """Compliance-Score der aktiven Org.

    Liefert score_prozent + Verteilung + Branchen-Median-Mock + Vergleichs-String.
    Branchen-Median ist HEUTE ein Mock (siehe compliance_score._BRANCHEN_MEDIAN_MOCK),
    Issue #262 ersetzt das durch echte benchmark_db-Auswertung.
    """
    atlas_repo = _get_atlas_repo(request)
    result = calculate_org_score(atlas_repo, db, ctx.org_id)
    return ComplianceScore(**result)


# ─── Issue #250: Calendar-Auto-Generation ────────────────────────────────────

@router.get("/calendar", response_model=list[CalendarEntryOut])
def get_calendar(
    request: Request,
    horizon_days: int = Query(default=180, ge=1, le=730),
    ctx: CurrentContext = Depends(require_role(*_ATLAS_READ_ROLES)),
    db: Session = Depends(get_db),
) -> list[CalendarEntryOut]:
    """Auto-generierter Mahn-Kalender der Org.

    Pro relevanter Pflicht (N1-Filter) werden 90/60/30/Fällig-Mahnungen
    erzeugt — Fälligkeit kommt aus org_pflicht_status.naechste_pruefung oder
    aus einer frequenz-basierten Schätzung (heute + freq-offset).
    """
    atlas_repo = _get_atlas_repo(request)
    entries = generate_calendar_for_org(
        atlas_repo, db, ctx.org_id, horizon_days=horizon_days,
    )
    return [
        CalendarEntryOut(
            pflicht_id=e.pflicht_id,
            titel=e.titel,
            faellig_am=e.faellig_am,
            mahn_typ=e.mahn_typ,
            verantwortlich=e.verantwortlich,
        )
        for e in entries
    ]


# ─── Issue #251: Profil-First-Wizard ─────────────────────────────────────────
#
# GET /profil  — komplettes OrgProfil (mit Defaults aus profil-vocabulary.yaml)
#                + Liste der explizit beantworteten Pfade
# PUT /profil  — partielles Update (Pfad-Notation → Wert); persistiert je Feld
#                eine OrgFact-Zeile mit fact_key='atlas.<feldname>'.
#
# Auth wie der Rest des Atlas-Tabs: nur Inhaber + QMB.
# 503 wenn Atlas-Mount fehlt (analog zu den anderen /atlas/-Endpoints).


@router.get("/profil", response_model=ProfilFelderRead)
def get_profil(
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> ProfilFelderRead:
    """Liefert das aktuelle OrgProfil + Liste der explizit beantworteten Felder.

    Defaults aus profil-vocabulary.yaml bleiben drin — die UI nutzt
    `geantwortete_felder`, um Fortschritt/Pflicht-Pings zu rendern.
    """
    _get_atlas_repo(request)  # 503 wenn Atlas nicht geladen
    data = build_profil_read(db, ctx.org_id)
    return ProfilFelderRead(**data)


@router.put("/profil", response_model=ProfilFelderUpdateResult)
def put_profil(
    payload: ProfilFelderUpdate,
    request: Request,
    ctx: CurrentContext = Depends(require_role(*_ATLAS_WRITE_ROLES)),
    db: Session = Depends(get_db),
) -> ProfilFelderUpdateResult:
    """Setzt einzelne Profil-Felder (Pfad-Notation als Keys).

    Schreibt je Feld einen OrgFact (source='manuell', confidence='explizit').
    Bei unbekannten oder typ-falschen Feldern: 422 mit Sammel-Fehler.

    Inferenz-Hook: nach erfolgreichem Update wird die N2-Inferenz automatisch
    nachgezogen (synchron in derselben Request) — sonst bliebe
    ``org_pflicht_status`` leer und der Chat-USP „Was gilt für mich?" lieferte
    Null. Fehler in der Inferenz brechen das Profil-Update NICHT (siehe
    ``run_inference_safe`` — best-effort).
    """
    atlas_repo = _get_atlas_repo(request)  # 503 wenn Atlas nicht geladen

    try:
        profil_dict, geaendert = apply_profil_update(
            db, ctx.org_id, payload.root, user_id=ctx.user.id,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from e

    # Hook: Inferenz nachziehen — nur wenn tatsächlich Felder geändert wurden.
    # Bei einem leeren / no-op-PUT muss die Inferenz nicht erneut laufen.
    if geaendert:
        run_inference_safe(
            db,
            ctx.org_id,
            atlas_repo,
            user_id=ctx.user.id,
            grund="Atlas-Inferenz (nach Profil-Update)",
        )

    return ProfilFelderUpdateResult(
        profil=ProfilFelderRead(**profil_dict),
        geaenderte_felder=geaendert,
    )
