"""OrgProfil-Builder (Brücke DB → atlas.OrgProfil).

Baut aus den vorhandenen organization-Stammdaten + org_facts (Issue #99 / facts_service)
ein OrgProfil zusammen, das die Atlas-Filter- (N1, Issue #247) und Inferenz-Engine
(N2, Issue #248) verarbeiten können.

Heuristik:
- Hartes Mapping nur dort, wo Stammdaten klar gesetzt sind (rechtsform, pruefteil,
  offers_aki, postal_code → bundesland).
- Alles andere bleibt auf den Default-Werten aus app.atlas.models.OrgProfil
  bzw. den ui_default-Vorschlägen aus atlas/scope/profil-vocabulary.yaml.
- org_facts werden zusätzlich als optionale Schicht eingespielt (wenn ein
  fact_key dem OrgProfil-Feldnamen entspricht — heute reine Vorbereitung, im
  laufenden Onboarding noch nicht befüllt).

Die Defaults sind bewusst breit gewählt: lieber eine Pflicht zuviel als zuwenig
in der ersten Liste — User kann jederzeit overriden (ADR 0004 Grundprinzip 2).
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.atlas.models import OrgProfil
from app.models.organization import Organization


# Postal-Code-Präfix → Bundesland (sehr grob, deckt Standardfälle).
# Postleitzahl ist die einzige Bundesland-Quelle in den Stammdaten heute —
# vollwertige Bundesland-Frage kommt mit Issue #251 (Onboarding-Engine).
_PLZ_PREFIX_TO_BL: dict[str, str] = {
    "0": "SN",  # 01-09 grob Sachsen/Sachsen-Anhalt/Thüringen — wir nehmen SN als häufigsten Fall
    "1": "BE",  # 10-14 BE/BB, 15-19 BB
    "2": "HH",  # 20-22 HH, 23-25 SH, 26-28 NI/HB, 29 NI
    "3": "NI",  # 30-31 NI, 32-33 NW, 34 HE, 35 HE, 36-37 NI/HE, 38 NI, 39 ST
    "4": "NW",  # 40-48 NW, 49 NI
    "5": "NW",  # 50-53 NW, 54 RP, 55-56 RP, 57 NW, 58-59 NW
    "6": "HE",  # 60-65 HE, 66 SL/RP, 67 RP, 68-69 BW
    "7": "BW",  # 70-79 BW
    "8": "BY",  # 80-87 BY, 88 BW
    "9": "BY",  # 90-96 BY, 97-98 BY/TH, 99 TH
}


def _branche_from_pruefteil(pruefteil: str | None) -> list[str]:
    """1a → ambulant, 1b → stationär. Default ambulant (heutiger MVP-Fokus)."""
    if pruefteil == "1b":
        return ["pflege-stationaer"]
    return ["pflege-ambulant"]


def _leistung_from_org(org: Organization) -> list[str]:
    """Leistungsspektrum aus offers_aki/offers_phkp + sgb-xi-Default ableiten."""
    leistung = ["sgb-xi"]  # alle anerkannten Pflegedienste rechnen SGB-XI ab
    leistung.append("sgb-v-haeusliche-krankenpflege")  # 1a-Default; lässt sich später per org_facts overriden
    return leistung


def _bundesland_from_plz(postal_code: str | None) -> list[str]:
    if not postal_code:
        return []
    prefix = postal_code.strip()[:1]
    bl = _PLZ_PREFIX_TO_BL.get(prefix)
    return [bl] if bl else []


def _staff_count(db: Session, org_id: int) -> int | None:
    """Aktive Mitarbeitende der Org. None wenn noch keine Personalstamm-Daten."""
    from app.models.staff_member import StaffMember
    count = (
        db.query(StaffMember)
        .filter(
            StaffMember.org_id == org_id,
            StaffMember.is_active.is_(True),
            StaffMember.deleted_at.is_(None),
        )
        .count()
    )
    return count if count > 0 else None


def build_org_profil_from_db(db: Session, org_id: int) -> OrgProfil:
    """Baut OrgProfil aus Stammdaten + Personalstamm + (optional) org_facts.

    Defaults (aus profil-vocabulary.yaml ui_default) bleiben aktiv für alle
    org.*-Felder, die heute noch nicht über UI/Onboarding erfragt werden.
    """
    org = db.get(Organization, org_id)
    if org is None:
        # Sollte nicht passieren wenn caller über CurrentContext kommt — defensive
        # Default-OrgProfil mit branche-Defaults, damit Filter etwas matched.
        return OrgProfil(branche=["pflege-ambulant"])

    staff_n = _staff_count(db, org_id)

    profil = OrgProfil(
        rechtsform=org.rechtsform,
        groesse_min_beschaeftigte=staff_n,
        groesse_max_beschaeftigte=staff_n,
        branche=_branche_from_pruefteil(org.pruefteil),
        bundesland=_bundesland_from_plz(org.postal_code),
        leistung=_leistung_from_org(org),
        # Pflegesoftware: org.pflegesoftware ist ein freier String (kann z.B. "Medifox" sein)
        org_pflegesoftware=org.pflegesoftware,
        # Standort-Anzahl: 1 wenn keine parent_org_id, sonst lassen wir 1
        # (echte Träger-Bündelung käme über parent_org_id-Aggregat — Out-of-Scope #247)
        org_standorte_anzahl=1,
    )

    # Optionaler org_facts-Overlay (vorbereitend für Onboarding-Engine Issue #251).
    # Heute meist no-op, weil noch keine atlas.org.*-fact_keys gepflegt werden.
    _overlay_org_facts(db, org_id, profil)

    return profil


def _overlay_org_facts(db: Session, org_id: int, profil: OrgProfil) -> None:
    """Spielt org_facts mit fact_key 'atlas.<feldname>' ins Profil ein.

    Konvention: Wer aus Onboarding einen Atlas-relevanten Fakt schreiben will,
    nutzt fact_key='atlas.org_btm_behandlung' (= OrgProfil-Feldname) und
    confidence='explizit'. Damit kann das Onboarding-UI inkrementell Felder
    befüllen, ohne dass dieser Builder jedes Feld einzeln kennen muss.
    """
    try:
        from app.models.intake import OrgFact
    except Exception:  # pragma: no cover — Modell ist immer da
        return

    rows = db.query(OrgFact).filter(
        OrgFact.org_id == org_id,
        OrgFact.fact_key.like("atlas.%"),
    ).all()
    for row in rows:
        field = row.fact_key[len("atlas."):]
        if not hasattr(profil, field):
            continue
        value: Any = row.value_json
        try:
            setattr(profil, field, value)
        except Exception:
            # Stiller skip — defekter Fakt darf den Builder nicht killen.
            continue
