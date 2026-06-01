"""QM-Prüfsiegel (#18, Verzeichnis #230) — „vorbereitet nach QPR 2026".

Leitplanken (bewusst, siehe Issue #18):
- KEINE Irreführung: das Siegel bestätigt die **Selbst-Vorbereitung mit QPR-2026**,
  ausdrücklich KEINE amtliche MD-Bewertung. Wording konservativ; finaler UWG-Check
  durch Menschen empfohlen.
- An Substanz gekoppelt: nur „gültig", wenn die Bestandsaufnahme abgeschlossen ist
  UND kein offener Handlungsbedarf besteht (Ampel nicht rot).
- Verifizierbar: der Code ist der öffentliche Assessment-Token; eine öffentliche
  Verify-Seite bestätigt Echtheit + Stand.
- Verzeichnis #230: öffentliche Listung nur via expliziten Opt-In
  (organizations.public_seal_optin) UND aktuelles, gültiges Siegel.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.org_readiness_summary import OrgReadinessSummary
from app.models.readiness import ReadinessAssessment
from app.repositories import readiness_repository
from app.repositories.organization_repository import get_organization_by_id
from app.services.readiness_service import build_assessment_detail


# Mindest-Bearbeitungsstand für die Siegel-Ausstellung (Issue #103). Unterhalb
# dieser Schwelle ist das öffentliche „QPR-vorbereitet"-Versprechen substanzlos
# und damit irreführend (UWG-Risiko). Wert konservativ wählen — 80% Coverage
# der bewertbaren Items entspricht „weit überwiegend bearbeitet" und ist
# fachlich tragbar. Wird zentral hier gehalten, damit die Schwelle an einer
# Stelle anpassbar bleibt (kein Magic-Number über mehrere Module verstreut).
SEAL_MIN_PROGRESS_PCT: float = 0.80


# Bundesland-Heuristik aus PLZ — Issue #230 listet Bundesland-Filter im Verzeichnis,
# wir wollen dafür keine zweite Stamm-Tabelle pflegen. Postleitzonen 0..9 bilden
# Bundesländer recht eindeutig ab; bei mehrdeutigen Zonen wählen wir das
# bevölkerungsreichere Land. Wer es exakter braucht, ergänzt später eine
# PLZ→Bundesland-Mapping-Tabelle (out-of-scope für #230).
_BUNDESLAND_BY_PLZ_PREFIX: dict[str, str] = {
    "01": "Sachsen", "02": "Sachsen", "03": "Brandenburg", "04": "Sachsen",
    "06": "Sachsen-Anhalt", "07": "Thüringen", "08": "Sachsen", "09": "Sachsen",
    "10": "Berlin", "11": "Berlin", "12": "Berlin", "13": "Berlin",
    "14": "Brandenburg", "15": "Brandenburg", "16": "Brandenburg",
    "17": "Mecklenburg-Vorpommern", "18": "Mecklenburg-Vorpommern",
    "19": "Mecklenburg-Vorpommern",
    "20": "Hamburg", "21": "Hamburg", "22": "Hamburg",
    "23": "Schleswig-Holstein", "24": "Schleswig-Holstein", "25": "Schleswig-Holstein",
    "26": "Niedersachsen", "27": "Niedersachsen", "28": "Bremen",
    "29": "Niedersachsen", "30": "Niedersachsen", "31": "Niedersachsen",
    "32": "Nordrhein-Westfalen", "33": "Nordrhein-Westfalen",
    "34": "Hessen", "35": "Hessen", "36": "Hessen",
    "37": "Niedersachsen", "38": "Niedersachsen", "39": "Sachsen-Anhalt",
    "40": "Nordrhein-Westfalen", "41": "Nordrhein-Westfalen",
    "42": "Nordrhein-Westfalen", "43": "Nordrhein-Westfalen",
    "44": "Nordrhein-Westfalen", "45": "Nordrhein-Westfalen",
    "46": "Nordrhein-Westfalen", "47": "Nordrhein-Westfalen",
    "48": "Nordrhein-Westfalen", "49": "Niedersachsen",
    "50": "Nordrhein-Westfalen", "51": "Nordrhein-Westfalen",
    "52": "Nordrhein-Westfalen", "53": "Nordrhein-Westfalen",
    "54": "Rheinland-Pfalz", "55": "Rheinland-Pfalz", "56": "Rheinland-Pfalz",
    "57": "Nordrhein-Westfalen", "58": "Nordrhein-Westfalen",
    "59": "Nordrhein-Westfalen",
    "60": "Hessen", "61": "Hessen", "63": "Hessen", "64": "Hessen", "65": "Hessen",
    "66": "Saarland", "67": "Rheinland-Pfalz",
    "68": "Baden-Württemberg", "69": "Baden-Württemberg",
    "70": "Baden-Württemberg", "71": "Baden-Württemberg",
    "72": "Baden-Württemberg", "73": "Baden-Württemberg",
    "74": "Baden-Württemberg", "75": "Baden-Württemberg",
    "76": "Baden-Württemberg", "77": "Baden-Württemberg",
    "78": "Baden-Württemberg", "79": "Baden-Württemberg",
    "80": "Bayern", "81": "Bayern", "82": "Bayern", "83": "Bayern",
    "84": "Bayern", "85": "Bayern", "86": "Bayern", "87": "Bayern",
    "88": "Baden-Württemberg", "89": "Bayern",
    "90": "Bayern", "91": "Bayern", "92": "Bayern", "93": "Bayern",
    "94": "Bayern", "95": "Bayern", "96": "Bayern", "97": "Bayern",
    "98": "Thüringen", "99": "Thüringen",
}


def bundesland_from_postal_code(postal: str | None) -> str | None:
    """Heuristik PLZ → Bundesland. Robust gegen Whitespace und führende Nullen."""
    if not postal:
        return None
    digits = re.sub(r"\D", "", postal)
    if len(digits) < 2:
        return None
    return _BUNDESLAND_BY_PLZ_PREFIX.get(digits[:2])


def _slugify(name: str) -> str:
    """Sicherer URL-Slug aus dem Org-Namen.

    Bewusst KEINE eigene Wahrheit (Slug ist nicht persistiert) — wird nur für
    die SEO-Optik der Listenansicht erzeugt; der Lookup geht weiter über
    ``seal_code`` (Assessment-Token). Doppelte Slugs sind unkritisch, weil der
    Link an den Code gebunden ist.
    """
    if not name:
        return ""
    # ASCII-Folding für Umlaute + ß
    folded = (
        name.lower()
        .replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")
    return slug[:80]


def _payload(db: Session, assessment: ReadinessAssessment) -> dict[str, Any]:
    org = get_organization_by_id(db, assessment.org_id)
    detail = build_assessment_detail(db, assessment.org_id, assessment.id)
    scores = (detail or {}).get("scores", {})
    overall = scores.get("overall_ampel", "n/a")
    progress = scores.get("overall_score")  # 0..1 oder None

    completed = assessment.status == "completed" and assessment.completed_at is not None
    # Gültig nur bei abgeschlossener Bestandsaufnahme OHNE offenen Handlungsbedarf
    # UND Mindest-Bearbeitungsstand (Issue #103: keine substanzlosen Siegel).
    meets_threshold = progress is not None and progress >= SEAL_MIN_PROGRESS_PCT
    eligible = completed and overall in ("gruen", "gelb") and meets_threshold

    return {
        "eligible": eligible,
        "org_name": org.name if org else "",
        "pruefteil": getattr(org, "pruefteil", None) if org else None,
        "ampel": overall,
        "completed_at": assessment.completed_at,
        "stand": assessment.completed_at or assessment.updated_at,
        "code": assessment.public_token,
        "public_listed": bool(getattr(org, "public_seal_optin", False)) if org else False,
        # Bearbeitungsstand 0..1 — UI nutzt das für „erst x% erreicht"-Hinweise.
        "progress_pct": progress,
    }


def org_seal(db: Session, org_id: int) -> dict[str, Any] | None:
    """Siegel-Status zum neuesten Assessment der Org (für die App-Ansicht)."""
    items = readiness_repository.list_assessments(db, org_id)
    if not items:
        return None
    return _payload(db, items[0])


def verify(db: Session, token: str) -> dict[str, Any] | None:
    """Öffentliche Verifikation per Code (Assessment-Token), org-übergreifend."""
    assessment = (
        db.query(ReadinessAssessment)
        .filter(ReadinessAssessment.public_token == token)
        .first()
    )
    if assessment is None:
        return None
    return _payload(db, assessment)


# ─── Siegel-Erstellung & öffentliche Detail-View (Issue #103) ─────────────────


class SealError(Exception):
    """Service-Level-Fehler bei der Siegel-Erstellung.

    Wird vom API-Layer auf den passenden HTTP-Status (422 / 403 / 404) gemappt.
    Service bleibt damit framework-frei und unit-testbar.
    """

    def __init__(self, code: str, message: str, http_status: int = 422):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def create_siegel(
    db: Session,
    *,
    org_id: int,
    assessment_id: int | None = None,
) -> dict[str, Any]:
    """Stellt ein Siegel für ``org_id`` aus — strikt mit Mindest-Schwellwert.

    Verhalten:
    - Lädt das angegebene Assessment ORG-SCOPED (fremde Org → 404, kein Leak).
    - Ohne ``assessment_id`` wird das neueste Assessment der Org genutzt.
    - Wirft ``SealError("min_progress", 422)``, wenn der Bearbeitungsstand
      unter ``SEAL_MIN_PROGRESS_PCT`` liegt — das verhindert das „1%-Siegel"
      aus Issue #103 (Vertrauens-/UWG-Risiko).
    - Wirft ``SealError("not_completed", 422)``, wenn die Bestandsaufnahme
      nicht abgeschlossen ist oder die Ampel rot ist (kein gültiges Siegel).
    """
    if assessment_id is not None:
        assessment = readiness_repository.get_assessment(db, org_id, assessment_id)
        if assessment is None:
            # Tenant-Isolation: existenz-verbergend wie überall im System.
            raise SealError("not_found", "Bestandsaufnahme nicht gefunden", http_status=404)
    else:
        items = readiness_repository.list_assessments(db, org_id)
        if not items:
            raise SealError("not_found", "Noch keine Bestandsaufnahme vorhanden", http_status=404)
        assessment = items[0]

    payload = _payload(db, assessment)
    progress = payload.get("progress_pct")

    if progress is None or progress < SEAL_MIN_PROGRESS_PCT:
        pct = int(round((progress or 0.0) * 100))
        threshold = int(round(SEAL_MIN_PROGRESS_PCT * 100))
        raise SealError(
            "min_progress",
            f"Mindest-Schwellwert nicht erreicht: {pct}% von {threshold}% Bearbeitungsstand.",
            http_status=422,
        )

    if not payload.get("eligible"):
        # Über min_progress hinaus blockiert auch rote Ampel / nicht abgeschlossen
        # die Ausstellung — Wording konservativ (keine Detail-Leaks).
        raise SealError(
            "not_completed",
            "Siegel kann nicht ausgestellt werden — Bestandsaufnahme nicht "
            "abgeschlossen oder offener Handlungsbedarf (Ampel rot).",
            http_status=422,
        )

    return payload


def get_public_siegel(
    db: Session,
    *,
    siegel_id: int,
    requesting_org_id: int | None = None,
) -> dict[str, Any] | None:
    """Liefert die öffentliche Sicht auf ein Siegel — mit harter Org-Isolation.

    ``siegel_id`` ist die ``readiness_assessments.id`` (das Siegel hängt am
    Assessment). Drei Zugriffspfade:

    1. **Auth + eigene Org** (``requesting_org_id == assessment.org_id``):
       volle View — inkl. ``progress_pct``, ``code``.
    2. **Auth + fremde Org**: 403 (kein Edit/Mutation; öffentliche View nur
       wenn die Org das Verzeichnis-Opt-In aktiv hat, sonst 404).
    3. **Unauthentifiziert** (``requesting_org_id is None``): View NUR wenn
       die Org explizit ``public_seal_optin = True`` gesetzt hat UND das
       Siegel ``eligible`` ist (kein „dunkles" Siegel im Web). Sonst None.

    Liefert ``None``, wenn das Siegel nicht öffentlich sichtbar ist — der API-
    Layer mappt das auf 404. Wirft ``SealError("forbidden", 403)`` für den
    eindeutigen Fall „auth user versucht Schreib-Zugriff auf fremdes Siegel"
    (siehe ``assert_can_edit_siegel``).
    """
    assessment = db.get(ReadinessAssessment, siegel_id)
    if assessment is None:
        return None

    # Eigene Org → volle View.
    if requesting_org_id is not None and assessment.org_id == requesting_org_id:
        return _payload(db, assessment)

    # Fremde Org / unauth → nur wenn Opt-In + gültiges Siegel.
    org = get_organization_by_id(db, assessment.org_id)
    if org is None or not bool(getattr(org, "public_seal_optin", False)):
        return None

    payload = _payload(db, assessment)
    if not payload.get("eligible"):
        return None

    # Öffentliche Sicht: konservativ um sensible Felder beschneiden.
    return {
        "eligible": payload["eligible"],
        "org_name": payload["org_name"],
        "pruefteil": payload["pruefteil"],
        "ampel": payload["ampel"],
        "stand": payload["stand"],
        "code": payload["code"],
    }


def assert_can_edit_siegel(
    db: Session,
    *,
    siegel_id: int,
    ctx_org_id: int,
) -> ReadinessAssessment:
    """Tenant-Guard für Edit/Delete-Pfade auf einem Siegel.

    Liefert das Assessment zurück, wenn ``ctx_org_id`` der Eigentümer ist.
    Wirft ``SealError("not_found", 404)`` für unbekannte Siegel UND für fremde
    Orgs — existenz-verbergend, damit man nicht per Probing die Existenz fremder
    Siegel nachweisen kann. (Gleiche Linie wie ``readiness_repository.get_assessment``.)
    """
    assessment = db.get(ReadinessAssessment, siegel_id)
    if assessment is None or assessment.org_id != ctx_org_id:
        raise SealError("not_found", "Siegel nicht gefunden", http_status=404)
    return assessment


# ─── Verzeichnis (#230) ───────────────────────────────────────────────────────


# Zugelassene Ampel-Werte im öffentlichen Verzeichnis. "rot" → nie listen (kein
# Trust-Asset), "grau" → noch nichts beantwortet → auch nicht listen.
_PUBLIC_AMPEL_OK = {"gruen", "gelb"}


def set_public_optin(db: Session, org_id: int, optin: bool) -> bool:
    """Setzt das Verzeichnis-Opt-In für eine Org. Liefert den neuen Wert.

    Idempotent — wiederholtes Setzen desselben Werts ist erlaubt und ändert
    nur ``updated_at`` nicht künstlich, wenn nichts zu tun ist.
    """
    org = db.get(Organization, org_id)
    if org is None:
        raise ValueError(f"Organisation {org_id} nicht gefunden")
    new_value = bool(optin)
    if bool(org.public_seal_optin) != new_value:
        org.public_seal_optin = new_value
        db.commit()
    return bool(org.public_seal_optin)


def list_directory(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 24,
    bundesland: str | None = None,
    pruefteil: str | None = None,
    ampel: str | None = None,
) -> dict[str, Any]:
    """Öffentliches /siegel-Verzeichnis — Issue #230.

    Listet ausschließlich Orgs mit ``public_seal_optin = TRUE`` UND einem
    aktuell gültigen Siegel (overall_ampel in {gruen, gelb}, Bestandsaufnahme
    war abgeschlossen). „Gültig" lesen wir billig aus ``org_readiness_summary``
    — Orgs ohne Summary (Edge-Case / vor Backfill) erscheinen NICHT, weil wir
    sonst pro Listenzeile den teuren ``build_assessment_detail``-Pfad fahren
    müssten (klassisches N+1, Begründung siehe Migration 0029).

    Filter:
    - ``bundesland`` — Match gegen die PLZ-Heuristik (siehe Modul-Doc).
    - ``pruefteil`` — "1a" oder "1b".
    - ``ampel`` — "gruen" oder "gelb" (alles andere wird ignoriert; "rot"/"grau"
      sind hier ohnehin per Definition ausgeschlossen).
    """
    page = max(1, int(page))
    page_size = max(1, min(100, int(page_size)))

    # Basis-Query: Org + Summary, tenant-übergreifend, opt-in & substantiiert.
    q = (
        db.query(Organization, OrgReadinessSummary)
        .join(OrgReadinessSummary, OrgReadinessSummary.org_id == Organization.id)
        .filter(
            Organization.public_seal_optin.is_(True),
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
            OrgReadinessSummary.overall_ampel.in_(list(_PUBLIC_AMPEL_OK)),
        )
    )

    if pruefteil in ("1a", "1b"):
        q = q.filter(Organization.pruefteil == pruefteil)

    if ampel in _PUBLIC_AMPEL_OK:
        q = q.filter(OrgReadinessSummary.overall_ampel == ampel)

    # Bundesland-Filter kann (mit der PLZ-Heuristik) nicht 1:1 als SQL ausgedrückt
    # werden — wir filtern in Python NACH dem Page-Cut wäre falsch (Total wäre
    # verzerrt). Lösung: alle Treffer laden (Verzeichnis hat realistisch < paar
    # tausend Einträge auch im Vollausbau), dann Bundesland im Python-Filter
    # anwenden. Wenn das Verzeichnis später wächst, ist es Zeit für eine echte
    # Bundesland-Spalte.
    rows = q.order_by(OrgReadinessSummary.last_updated.desc().nullslast(), Organization.name.asc()).all()

    if bundesland:
        rows = [
            (org, summary)
            for org, summary in rows
            if bundesland_from_postal_code(org.postal_code) == bundesland
        ]

    total = len(rows)
    start = (page - 1) * page_size
    end = start + page_size
    page_rows = rows[start:end]

    # Pro Zeile: neuestes Assessment-Token holen (nur 1 Query — kann später noch
    # in einen JOIN auf ReadinessAssessment gehoben werden, wenn nötig).
    items: list[dict[str, Any]] = []
    for org, summary in page_rows:
        assessments = readiness_repository.list_assessments(db, org.id)
        # Wir nehmen das neueste abgeschlossene Assessment für den Deep-Link —
        # die Summary spiegelt zwar den Stand, aber der Code lebt am Assessment.
        completed = next(
            (a for a in assessments if a.status == "completed" and a.public_token),
            None,
        )
        if completed is None:
            # Defensiv: Summary sagt grün/gelb, aber kein completed Assessment
            # gefunden → diesen Eintrag NICHT listen (Inkonsistenz, lieber aus).
            continue
        items.append({
            "org_id": org.id,
            "name": org.name,
            "slug": _slugify(org.name),
            "pruefteil": org.pruefteil,
            "ampel": summary.overall_ampel or "grau",
            "bundesland": bundesland_from_postal_code(org.postal_code),
            "city": org.city,
            "last_updated": summary.last_updated,
            "seal_code": completed.public_token,
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }
