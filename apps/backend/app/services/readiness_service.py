"""Readiness-Service — Kernlogik für QPR-Readiness-Check.

Enthält:
- compute_scores(): reine Funktion, kein DB/IO, unit-testbar.
- build_assessment_detail(): lädt Katalogbaum + Antworten, ruft compute_scores.
- build_gaps(): Items mit Handlungsbedarf (offen/teilweise/fehlend).
- Audit-Calls bei Mutationen.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy.orm import Session

from app.repositories import checklist_repository, readiness_repository
from app.services import audit_service

if TYPE_CHECKING:
    from app.models.readiness import ReadinessAnswer, ReadinessAssessment

# QPR-Feinschliff: typ-bewusste Bewertung statt generischer Ampel.
# A/B/C/D (personenbezogen), ja/nein/tnz (binär), Freitext (ohne Score).
_ABCD_RANK = {"A": 0, "B": 1, "C": 2, "D": 3}
_EXCLUDED = {"entfaellt", "nicht_zutreffend", "tnz"}


def _normalize_status(status: str | None, typ: str) -> str:
    """Bildet (Alt-)Status auf die Buckets des jeweiligen Bewertungstyps ab.
    Erlaubt, dass Alt-Assessments (erfuellt/teilweise/...) weiter dargestellt werden."""
    if status is None:
        return "offen"
    if typ == "ABCD":
        return {"erfuellt": "A", "teilweise": "B", "nicht_zutreffend": "entfaellt"}.get(status, status)
    if typ == "binaer":
        return {"erfuellt": "ja", "teilweise": "nein", "nicht_zutreffend": "tnz"}.get(status, status)
    return status  # freitext


def _ampel_from_abcd(worst: str | None, has_offen: bool) -> str:
    """Übergangs-Ampel aus A/B/C/D — kanonisch zu readiness_engine.qb_ampel (#32).
    NICHT die amtliche Bewertung. Spiegelt NUR beantwortete Items: unbeantwortet
    ist KEINE Lücke (→ Vollständigkeit zeigt der Bearbeitungsstand-Prozentwert,
    nicht die Ampel). has_offen erzwingt daher KEIN Gelb mehr (behebt
    „unberührter QB = gelb"-Divergenz Plan↔Dashboard↔Report).

    Rückgabewert "grau" (statt "n/a") harmoniert mit readiness_engine.qb_ampel()
    (gleiche Ampelskala: gruen/gelb/rot/grau — #32 QB-Divergenz-Fix)."""
    if worst in ("C", "D"):
        return "rot"
    if worst == "B":
        return "gelb"
    if worst == "A":
        return "gruen"
    return "grau"  # nichts Bewertbares beantwortet → neutral; kanonisch zu engine (#32)


def compute_scores(
    catalog_tree: list,  # list of ChecklistAspect objects with ._items
    answers_by_item_id: dict[int, str],  # item_id → status string
) -> dict[str, Any]:
    """Berechnet QB-Scores und Gesamt-Score.

    WICHTIG — Vertrag „score" (#2/K2): ``score`` (je QB wie gesamt) ist der
    **Bearbeitungsstand** = Anteil beantworteter bewertbarer Items, KEINE
    Qualitätsnote. Er ist bewusst UNABHÄNGIG von der ``ampel``: ein vollständig
    beantworteter Bereich kann ``score == 1.0`` UND ``ampel == "rot"`` haben
    (alle Fragen beantwortet, inhaltlich aber C/D). Das ist gewollt — NICHT zu
    einer gewichteten „Note" umbauen (die amtliche QPR kennt keine Aggregation;
    eine erfundene Gewichtung wäre irreführend und nicht abnahmefähig). Die UI
    labelt ``score`` daher überall als „Bearbeitungsstand – keine Qualitätsnote".

    Args:
        catalog_tree:       Liste von Aspekt-Objekten (mit ._items Attribut).
        answers_by_item_id: Mapping item_id → status-String.

    Returns:
        dict mit:
          - qb_scores: {qb_key: {"score": float|None, "ampel": str, "items_total": int,
                                  "items_answered": int, "items_excluded": int}}
          - overall_score: float | None
          - overall_ampel: str
          - total_items: int
          - total_answered: int
          - total_excluded: int
    """
    # Items + Bewertungstyp je QB sammeln (Typ ist je QB einheitlich).
    qbs: dict[str, list] = {}
    qb_typ: dict[str, str] = {}
    for aspect in catalog_tree:
        key = aspect.qb_key
        qbs.setdefault(key, [])
        qb_typ.setdefault(key, getattr(aspect, "bewertungstyp", "ABCD") or "ABCD")
        for item in aspect._items:
            qbs[key].append(item)

    qb_scores: dict[str, dict[str, Any]] = {}
    total_items = 0
    total_answered = 0
    total_excluded = 0
    # Übergangs-Gesamtfortschritt (NICHT als Qualitätsnote zu lesen).
    overall_assessable = 0
    overall_done = 0

    for qb_key, items in qbs.items():
        typ = qb_typ.get(qb_key, "ABCD")
        counts: dict[str, int] = {}
        answered = 0
        excluded = 0
        assessable = 0

        for item in items:
            total_items += 1
            st = _normalize_status(answers_by_item_id.get(item.id), typ)
            counts[st] = counts.get(st, 0) + 1
            if st in _EXCLUDED:
                excluded += 1
                total_excluded += 1
                continue
            assessable += 1
            if st != "offen":
                answered += 1
                total_answered += 1

        has_offen = counts.get("offen", 0) > 0
        overall_assessable += assessable
        overall_done += answered

        if typ == "ABCD":
            worst = None
            for s in ("D", "C", "B", "A"):
                if counts.get(s, 0) > 0:
                    worst = s
                    break
            vollstaendig = assessable > 0 and not has_offen
            qb_scores[qb_key] = {
                "bewertungstyp": "ABCD",
                "counts": counts,
                "worst": worst,
                "vollstaendig": vollstaendig,
                "ampel": _ampel_from_abcd(worst, has_offen),
                "score": round(answered / assessable, 4) if assessable else None,
                "items_total": len(items),
                "items_answered": answered,
                "items_excluded": excluded,
            }
        elif typ == "binaer":
            nein = counts.get("nein", 0)
            ja = counts.get("ja", 0)
            alle_ja = ja > 0 and nein == 0 and not has_offen
            # kanonisch: unbeantwortet erzwingt kein Gelb (binär kennt kein „teilweise").
            # "grau" statt "n/a" — harmonisiert mit readiness_engine.qb_ampel() (#32)
            ampel = "rot" if nein > 0 else ("gruen" if ja > 0 else "grau")
            qb_scores[qb_key] = {
                "bewertungstyp": "binaer",
                "counts": counts,
                "worst": "nein" if nein > 0 else None,
                "vollstaendig": assessable > 0 and not has_offen,
                "alle_ja": alle_ja,
                "ampel": ampel,
                "score": round(ja / assessable, 4) if assessable else None,
                "items_total": len(items),
                "items_answered": answered,
                "items_excluded": excluded,
            }
        else:  # freitext (QB4/1a, QB2/1b) — kein Score
            # "grau" statt "n/a" — harmonisiert mit readiness_engine.qb_ampel() (#32)
            qb_scores[qb_key] = {
                "bewertungstyp": "freitext",
                "counts": counts,
                "worst": None,
                "vollstaendig": not has_offen,
                "ampel": "grau",
                "score": None,
                "items_total": len(items),
                "items_answered": answered,
                "items_excluded": excluded,
            }

    # Kein amtlicher Gesamtscore (Quelle belegt keine Aggregation). Übergangswert =
    # reiner Selbsteinschätzungs-Fortschritt; overall_ampel transitional aus QB-Ampeln.
    overall_score = round(overall_done / overall_assessable, 4) if overall_assessable else None
    qb_ampel_vals = {v.get("ampel") for v in qb_scores.values()}
    if "rot" in qb_ampel_vals:
        overall_ampel = "rot"
    elif "gelb" in qb_ampel_vals:
        overall_ampel = "gelb"
    elif "gruen" in qb_ampel_vals:
        overall_ampel = "gruen"
    else:
        overall_ampel = "grau"  # kanonisch zu readiness_engine (#32); war "n/a"

    # Erklärtext: welcher QB treibt die Gesamtampel (#71)
    if overall_ampel in ("rot", "gelb"):
        worst_qbs = sorted(k for k, v in qb_scores.items() if v.get("ampel") == overall_ampel)
        label = "Handlungsbedarf" if overall_ampel == "rot" else "in Arbeit"
        overall_ampel_reason = (
            f"Gesamtampel {overall_ampel} wegen {label} in: {', '.join(worst_qbs)}. "
            "Der Bearbeitungsstand misst Vollständigkeit, die Ampel den schwersten Befund."
        )
    elif overall_ampel == "gruen":
        overall_ampel_reason = "Alle Prüfbereiche sind bereit."
    else:
        overall_ampel_reason = "Noch keine Prüfbereiche bewertet."

    return {
        "qb_scores": qb_scores,
        "overall_score": overall_score,
        "overall_ampel": overall_ampel,
        "overall_ampel_reason": overall_ampel_reason,
        "total_items": total_items,
        "total_answered": total_answered,
        "total_excluded": total_excluded,
    }


def _filter_tree(db: Session, org_id: int, catalog_tree: list) -> list:
    """Blendet nicht angebotene Spezial-Aspekte (AKI/pHKP) aus, damit sie nicht
    als Lücke / im Score erscheinen (konsistent zur Katalog-Anzeige)."""
    from app.repositories.organization_repository import get_organization_by_id
    org = get_organization_by_id(db, org_id)
    if org is None:
        return catalog_tree
    return checklist_repository.filter_tree_for_org(catalog_tree, org)


def build_assessment_detail(
    db: Session,
    org_id: int,
    assessment_id: int,
) -> dict[str, Any] | None:
    """Lädt Assessment + Katalogbaum + Antworten, berechnet Scores.

    Gibt None zurück wenn Assessment nicht gefunden / falsche Org.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None

    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    catalog_tree = _filter_tree(db, org_id, catalog_tree)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}

    scores = compute_scores(catalog_tree, answers_by_item_id)
    return {
        "assessment": assessment,
        "scores": scores,
        "answers": answers,
    }


# Rang der Ampel für Jahresvergleich (höher = besser). grau = nicht bewertbar.
_AMPEL_RANK = {"gruen": 3, "gelb": 2, "rot": 1, "grau": 0}


def build_verlauf(db: Session, org_id: int) -> dict[str, Any]:
    """Jahres-Verlauf der abgeschlossenen Readiness-Checks (#Versionierung).

    Pro Prüfjahr zählt der zuletzt abgeschlossene Check als „Jahres-Stand". Liefert
    je Jahr Gesamt-Bearbeitungsstand + Gesamt-Ampel + QB-Ampeln, aufsteigend nach
    Jahr, samt Veränderung zum Vorjahr (Score-Delta + QB-Ampel besser/schlechter),
    damit Verbesserungen erkennbar werden.
    """
    completed = readiness_repository.list_completed_assessments(db, org_id)

    # Pro Jahr den zuletzt abgeschlossenen Check (Liste ist completed_at-absteigend).
    latest_per_year: dict[int, Any] = {}
    for a in completed:
        if a.pruefjahr not in latest_per_year:
            latest_per_year[a.pruefjahr] = a

    jahre: list[dict[str, Any]] = []
    for jahr in sorted(latest_per_year.keys()):
        a = latest_per_year[jahr]
        detail = build_assessment_detail(db, org_id, a.id)
        if detail is None:  # pragma: no cover — defensiv
            continue
        scores = detail["scores"]
        qb_ampeln = {k: v["ampel"] for k, v in scores["qb_scores"].items()}
        jahre.append(
            {
                "pruefjahr": jahr,
                "assessment_id": a.id,
                "public_token": a.public_token,
                "title": a.title,
                "completed_at": a.completed_at,
                "overall_score": scores["overall_score"],
                "overall_ampel": scores["overall_ampel"],
                "qb_ampeln": qb_ampeln,
                # wird unten gegen das Vorjahr gefüllt:
                "score_delta": None,
                "qb_changes": {},
            }
        )

    # Veränderung zum jeweils vorhergehenden Jahres-Stand.
    for i in range(1, len(jahre)):
        cur, prev = jahre[i], jahre[i - 1]
        if cur["overall_score"] is not None and prev["overall_score"] is not None:
            cur["score_delta"] = round(cur["overall_score"] - prev["overall_score"], 4)
        changes: dict[str, str] = {}
        for qb, ampel in cur["qb_ampeln"].items():
            prev_ampel = prev["qb_ampeln"].get(qb)
            if prev_ampel is None:
                continue
            cur_rank = _AMPEL_RANK.get(ampel, 0)
            prev_rank = _AMPEL_RANK.get(prev_ampel, 0)
            if cur_rank > prev_rank:
                changes[qb] = "besser"
            elif cur_rank < prev_rank:
                changes[qb] = "schlechter"
            else:
                changes[qb] = "gleich"
        cur["qb_changes"] = changes

    return {"jahre": jahre, "anzahl_jahre": len(jahre)}


def build_gaps(
    db: Session,
    org_id: int,
    assessment_id: int,
) -> dict[str, Any] | None:
    """Liefert Items mit Handlungsbedarf (offen/teilweise/ohne Antwort).

    Gibt None zurück wenn Assessment nicht gefunden.
    """
    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None

    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    catalog_tree = _filter_tree(db, org_id, catalog_tree)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    answers_by_item_id = {a.item_id: a.status for a in answers}
    answers_map = {a.item_id: a for a in answers}

    gaps_by_qb: dict[str, list[dict[str, Any]]] = {}
    # F2 (UI/UX-Plan): unbeantwortete Punkte auftragsabhängiger Leistungen
    # sind keine Lücke — der Dienst hat die Leistung evtl. gar nicht im
    # Auftrag. Sie werden gezählt und der UI als "wartet auf Zuordnung"
    # gemeldet statt die Lückenliste aufzublähen (vorher ~25 Schein-Lücken).
    # Aktiv bewertete C/D/nein-Punkte zählen weiterhin voll.
    auftragsabhaengig_offen = 0

    for aspect in catalog_tree:
        qb_key = aspect.qb_key
        typ = getattr(aspect, "bewertungstyp", "ABCD") or "ABCD"
        aspect_auftrag = getattr(aspect, "auftragsabhaengig", False)
        for item in aspect._items:
            raw = answers_by_item_id.get(item.id)
            st = _normalize_status(raw, typ)
            if aspect_auftrag and st == "offen":
                auftragsabhaengig_offen += 1
                continue
            # Lücke je Bewertungstyp:
            #   ABCD    → C/D/offen (B = Hinweis, kein Blocker; A/entfaellt nie)
            #   binaer  → nein/offen (ja/tnz nie)
            #   freitext→ NIE eine Lücke (kein Bewertungsbereich, z. B. QB4/1a,
            #             QB2/1b) — konsistent zu readiness_engine.ItemReadiness.is_gap
            #             (verlangt scorable). Unbeantwortet ist hier kein Defizit.
            if typ == "ABCD":
                is_gap = st in ("C", "D", "offen")
            elif typ == "binaer":
                is_gap = st in ("nein", "offen")
            else:
                is_gap = False
            if not is_gap:
                continue
            gaps_by_qb.setdefault(qb_key, [])
            answer = answers_map.get(item.id)
            gaps_by_qb[qb_key].append({
                "item_id": item.id,
                "item_code": item.item_code,
                "text": item.text,
                "evidence_hint": item.evidence_hint,
                "status": st,
                "bewertungstyp": typ,
                "negative_folgen": getattr(answer, "negative_folgen", None) if answer else None,
                "note": answer.note if answer else None,
                "aspect_code": aspect.aspect_code,
                "aspect_title": aspect.aspect_title,
                "answer_id": answer.id if answer else None,
            })

    return {
        "assessment_id": assessment_id,
        "gaps_by_qb": gaps_by_qb,
        "total_gaps": sum(len(v) for v in gaps_by_qb.values()),
        "auftragsabhaengig_offen": auftragsabhaengig_offen,
    }


# ─── P2: objektive Bereitschaft + Maßnahmenplan (Engine-Verdrahtung) ─────────


def _pruefteil_for(db: Session, org_id: int) -> str:
    from app.repositories.organization_repository import get_organization_by_id
    org = get_organization_by_id(db, org_id)
    return getattr(org, "pruefteil", "1a") or "1a"


def _intake_by_item(db: Session, org_id: int, assessment) -> dict[int, list]:
    """Normalisiert intake_responses → IntakeQuestionAnswer je item_id (P2 §6.3).

    Robust: liefert {} wenn das intake-Schema (P4) noch nicht migriert ist oder
    keine Antworten existieren — dann greift der Legacy-Pfad.
    """
    from app.services import readiness_engine as eng
    try:
        from app.repositories import intake_repository
    except Exception:  # pragma: no cover — intake noch nicht vorhanden
        return {}

    # Items des Assessment-Baums.
    tree = checklist_repository.get_tree(db, assessment.version_id)
    item_ids = [it.id for asp in tree for it in asp._items]
    try:
        questions = intake_repository.list_questions_for_items(db, item_ids)
        if not questions:
            return {}
        q_by_id = {q.id: q for q in questions}
        q_ids = [q.id for q in questions]
        options = intake_repository.list_options_for_questions(db, q_ids)
        opt_signal = {o.id: getattr(o, "signal", None) for o in options}
        actions = intake_repository.list_actions_for_options(db, [o.id for o in options])
        actions_by_opt: dict[int, list] = {}
        for a in actions:
            actions_by_opt.setdefault(a.option_id, []).append(a)
        responses = intake_repository.list_responses(db, org_id, assessment.id)
    except Exception:  # pragma: no cover
        return {}

    out: dict[int, list] = {}
    for r in responses:
        q = q_by_id.get(r.question_id)
        if q is None:
            continue
        sigs = tuple(
            opt_signal.get(oid) for oid in (r.selected_option_ids or [])
            if opt_signal.get(oid)
        )
        chosen_actions: list[tuple[str, str]] = []
        for oid in (r.selected_option_ids or []):
            for a in actions_by_opt.get(oid, []):
                chosen_actions.append((a.action_kind, a.target))
        answer = eng.IntakeQuestionAnswer(
            question_key=getattr(q, "question_key", ""),
            input_kind=getattr(q, "input_kind", "single") or "single",
            option_signals=sigs,
            freetext_present=bool(r.freetext and r.freetext.strip()),
            chosen_actions=tuple(chosen_actions),
        )
        out.setdefault(q.item_id, []).append(answer)
    return out


def build_readiness(db: Session, org_id: int, assessment_id: int) -> dict | None:
    """Objektive Bereitschaft (P2 §5.1) — reine Engine über build_facts.

    Gibt das additive ``readiness``-Dict zurück (oder None bei unbekanntem
    Assessment). Schreibt NICHTS.
    """
    from app.services import facts_service, readiness_engine as eng

    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None
    pruefteil = _pruefteil_for(db, org_id)
    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    facts = facts_service.build_facts(db, org_id)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    legacy_by_item = {a.item_id: a.status for a in answers}
    intake_by_item = _intake_by_item(db, org_id, assessment)

    result = eng.derive(
        catalog_tree, facts, intake_by_item, legacy_by_item, pruefteil=pruefteil
    )
    return result.readiness


def build_plan(db: Session, org_id: int, assessment_id: int) -> dict | None:
    """Maßnahmenplan (P2 §5.2, Nachfolger build_gaps) — reine Engine.

    Liefert {assessment_id, staerken, todos_by_qb, total_todos} oder None.
    """
    from app.services import facts_service, readiness_engine as eng

    assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
    if assessment is None:
        return None
    pruefteil = _pruefteil_for(db, org_id)
    catalog_tree = checklist_repository.get_tree(db, assessment.version_id)
    facts = facts_service.build_facts(db, org_id)
    answers = readiness_repository.list_answers(db, org_id, assessment_id)
    legacy_by_item = {a.item_id: a.status for a in answers}
    intake_by_item = _intake_by_item(db, org_id, assessment)

    plan = eng.build_action_plan(
        catalog_tree, facts, intake_by_item, legacy_by_item, pruefteil=pruefteil
    )
    return {
        "assessment_id": assessment_id,
        "staerken": [
            {
                "item_code": s.item_code,
                "qb_key": s.qb_key,
                "titel": s.titel,
                "beleg": {"kind": s.beleg_kind} if s.beleg_kind else None,
            }
            for s in plan.staerken
        ],
        "todos_by_qb": {
            qb: [
                {
                    "item_code": t.item_code,
                    "qb_key": t.qb_key,
                    "titel": t.titel,
                    "warum": t.warum,
                    "aktion": {"typ": t.aktion[0], "target": t.aktion[1]} if t.aktion else None,
                    "prioritaet": t.prioritaet,
                    "severe": t.severe,
                }
                for t in todos
            ]
            for qb, todos in plan.todos_by_qb.items()
        },
        "total_todos": plan.total_todos,
    }


# ─── Denormalisierte Summary für Portfolio-Hot-Path (Issue #223 part 2) ─────


def recompute_org_summary(db: Session, org_id: int) -> None:
    """Aktualisiert die ``org_readiness_summary``-Zeile dieser Org.

    Lese-Sicht für das Portfolio (siehe Modell-Header). Nutzt das neueste
    Assessment der Org (egal ob in_progress oder completed — das Portfolio zeigt
    den aktuellen Stand, nicht nur den abgeschlossenen). Wenn die Org noch kein
    Assessment hat, passiert nichts; das Portfolio fällt auf den Legacy-Pfad
    zurück.

    Aufruf NACH dem Schreibvorgang (gleicher Transaktionskontext der Session)
    aus ``upsert_answer`` und ``complete_assessment``. Defensiv: Fehler beim
    Recompute lassen den eigentlichen Schreibvorgang unangetastet — die Summary
    ist eine Lese-Optimierung, kein Lock auf der Quellwahrheit. Bei Inkonsistenz
    repariert ``scripts.backfill_readiness_summary`` idempotent.

    Idempotent: UPDATE-then-INSERT-Fallback (kein DB-spezifisches ON CONFLICT —
    funktioniert auf SQLite/Postgres gleich, ohne dialect-Imports).
    """
    from app.models.org_readiness_summary import OrgReadinessSummary

    try:
        assessments = readiness_repository.list_assessments(db, org_id)
        if not assessments:
            return
        latest = assessments[0]
        detail = build_assessment_detail(db, org_id, latest.id)
        if detail is None:
            return
        sc = detail["scores"]
        bereiche_rot = sum(
            1 for v in sc.get("qb_scores", {}).values() if v.get("ampel") == "rot"
        )
        values = dict(
            overall_ampel=sc.get("overall_ampel"),
            overall_score=sc.get("overall_score"),
            bereiche_rot=bereiche_rot,
            total_items=sc.get("total_items"),
            total_answered=sc.get("total_answered"),
            last_updated=latest.updated_at or datetime.utcnow(),
        )

        existing = db.get(OrgReadinessSummary, org_id)
        if existing is not None:
            for k, v in values.items():
                setattr(existing, k, v)
        else:
            db.add(OrgReadinessSummary(org_id=org_id, **values))
        db.commit()
    except Exception:  # pragma: no cover — Lese-Optimierung darf Hauptpfad nicht brechen
        db.rollback()


# ─── Mutation-Helpers mit Audit ──────────────────────────────────────────────


def create_assessment(
    db: Session,
    *,
    org_id: int,
    version_id: int,
    title: str | None,
    user_id: int,
    pruefjahr: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[ReadinessAssessment, bool]:
    """Erstellt ein neues Assessment oder gibt das aktive zurück (idempotent).

    ``pruefjahr`` ist explizit wählbar (z. B. um sich vorausschauend für das
    nächste Prüfjahr vorzubereiten); ohne Angabe wird das aktuelle Jahr gesetzt.

    Returns:
        (assessment, created) — created=True wenn neu angelegt, False wenn bereits vorhanden.
    """
    from datetime import datetime

    existing = readiness_repository.get_active_assessment(db, org_id)
    if existing is not None:
        return existing, False

    jahr = pruefjahr if pruefjahr is not None else datetime.utcnow().year

    assessment = readiness_repository.create_assessment(
        db,
        org_id=org_id,
        version_id=version_id,
        title=title,
        created_by_user_id=user_id,
        pruefjahr=jahr,
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=org_id,
        action="readiness.create",
        entity_type="readiness_assessment",
        entity_id=assessment.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"title": title, "version_id": version_id, "pruefjahr": jahr},
    )
    return assessment, True


def upsert_answer(
    db: Session,
    *,
    org_id: int,
    assessment_id: int,
    item_id: int,
    status: str,
    note: str | None,
    user_id: int,
    negative_folgen: bool | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ReadinessAnswer:

    answer = readiness_repository.upsert_answer(
        db,
        org_id=org_id,
        assessment_id=assessment_id,
        item_id=item_id,
        status=status,
        note=note,
        user_id=user_id,
        negative_folgen=negative_folgen,
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=org_id,
        action="readiness.answer",
        entity_type="readiness_answer",
        entity_id=answer.id,
        ip_address=ip_address,
        user_agent=user_agent,
        payload={"item_id": item_id, "status": status},
    )
    # Portfolio-Cache aktuell halten (Issue #223 part 2). Innerhalb derselben
    # Session — Recompute liest die soeben commiteten Antworten.
    recompute_org_summary(db, org_id)
    return answer


def complete_assessment(
    db: Session,
    *,
    assessment: ReadinessAssessment,
    user_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ReadinessAssessment:

    assessment = readiness_repository.update_assessment(
        db,
        assessment,
        status="completed",
        completed_at=datetime.utcnow(),
    )
    audit_service.log(
        db,
        user_id=user_id,
        org_id=assessment.org_id,
        action="readiness.complete",
        entity_type="readiness_assessment",
        entity_id=assessment.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    # Portfolio-Cache aktuell halten (Issue #223 part 2).
    recompute_org_summary(db, assessment.org_id)
    return assessment
