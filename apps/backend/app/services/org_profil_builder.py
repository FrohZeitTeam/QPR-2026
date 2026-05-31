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


# Postal-Code-Präfix → Bundesland (2-stellig, deutlich präziser als 1-stellig).
# Postleitzahl ist die einzige Bundesland-Quelle in den Stammdaten heute —
# vollwertige Bundesland-Frage kommt mit Issue #251 (Onboarding-Engine).
#
# Quelle: PLZ-Gebiete der Deutschen Post (Stand 2026). Bei Mehrdeutigkeiten
# wurde das dominierende Bundesland gewählt; vor Atlas-Reife review wird das
# durch echte Stammdaten ersetzt.
_PLZ_2_TO_BL: dict[str, str] = {
    # 0xxxx — Sachsen/Sachsen-Anhalt/Thüringen
    "01": "SN", "02": "SN", "03": "BB", "04": "SN", "06": "ST", "07": "TH",
    "08": "SN", "09": "SN",
    # 1xxxx — Berlin/Brandenburg/Mecklenburg-Vorpommern
    "10": "BE", "11": "BE", "12": "BE", "13": "BE", "14": "BB", "15": "BB",
    "16": "BB", "17": "MV", "18": "MV", "19": "MV",
    # 2xxxx — Hamburg/Schleswig-Holstein/Niedersachsen/Bremen
    "20": "HH", "21": "HH", "22": "HH", "23": "SH", "24": "SH", "25": "SH",
    "26": "NI", "27": "NI", "28": "HB", "29": "NI",
    # 3xxxx — Niedersachsen/NRW/Hessen/Sachsen-Anhalt
    "30": "NI", "31": "NI", "32": "NW", "33": "NW", "34": "HE", "35": "HE",
    "36": "HE", "37": "NI", "38": "NI", "39": "ST",
    # 4xxxx — NRW
    "40": "NW", "41": "NW", "42": "NW", "43": "NW", "44": "NW", "45": "NW",
    "46": "NW", "47": "NW", "48": "NW", "49": "NI",
    # 5xxxx — NRW/Rheinland-Pfalz
    "50": "NW", "51": "NW", "52": "NW", "53": "NW", "54": "RP", "55": "RP",
    "56": "RP", "57": "NW", "58": "NW", "59": "NW",
    # 6xxxx — Hessen/Rheinland-Pfalz/Saarland/Baden-Württemberg
    "60": "HE", "61": "HE", "63": "HE", "64": "HE", "65": "HE", "66": "SL",
    "67": "RP", "68": "BW", "69": "BW",
    # 7xxxx — Baden-Württemberg
    "70": "BW", "71": "BW", "72": "BW", "73": "BW", "74": "BW", "75": "BW",
    "76": "BW", "77": "BW", "78": "BW", "79": "BW",
    # 8xxxx — Bayern
    "80": "BY", "81": "BY", "82": "BY", "83": "BY", "84": "BY", "85": "BY",
    "86": "BY", "87": "BY", "88": "BW", "89": "BY",
    # 9xxxx — Bayern/Thüringen
    "90": "BY", "91": "BY", "92": "BY", "93": "BY", "94": "BY", "95": "BY",
    "96": "BY", "97": "BY", "98": "TH", "99": "TH",
}


def _branche_from_pruefteil(pruefteil: str | None) -> list[str]:
    """1a → ambulant, 1b → stationär. Default ambulant (heutiger MVP-Fokus)."""
    if pruefteil == "1b":
        return ["pflege-stationaer"]
    return ["pflege-ambulant"]


def _leistung_default() -> list[str]:
    """Konservativer Default — wird durch atlas.leistung-Overlay präzisiert,
    bis das Onboarding (Issue #251) eine echte Multi-Select-Frage stellt."""
    return ["sgb-xi", "sgb-v-haeusliche-krankenpflege"]


def _bundesland_from_plz(postal_code: str | None) -> list[str]:
    """2-stelliges PLZ-Präfix → Bundesland (Heuristik).

    Strikt: nur deutsche 5-stellige PLZ (5 Ziffern) ODER 2-stelliges Präfix
    werden akzeptiert. Fremde Formate (AB123, GB-EH1) → []. Heuristik hat
    bekannte Grenzfälle bei PLZ-Räumen die mehrere Bundesländer abdecken
    (z.B. 21xx HH/NI/SH — wir nehmen die Mehrheits-Zuordnung). Wird durch
    echte Bundesland-Frage in Issue #251 abgelöst.
    """
    if not postal_code:
        return []
    stripped = postal_code.strip()
    if not stripped or not stripped[0].isdigit():
        return []
    # Pure-digits-Präfix erlauben (2-5 Stellen). Fremde Formate raus.
    digits_only = "".join(c for c in stripped if c.isdigit())
    if len(digits_only) < 2:
        return []
    # Nur die ersten 2 Ziffern sind relevant — Mehrdeutigkeiten gehen verloren
    bl = _PLZ_2_TO_BL.get(digits_only[:2])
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
        leistung=_leistung_default(),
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
        value: Any = row.value_json
        # Sub-dict-Pfad ('org_bestehende_rollen.pdl') — merge in dict-Feld.
        # Konvention vom Profil-Wizard (Issue #251): pro Sub-Key eine OrgFact-Zeile.
        if "." in field:
            top, _, sub = field.partition(".")
            current = getattr(profil, top, None)
            if isinstance(current, dict):
                try:
                    current[sub] = value
                    setattr(profil, top, current)
                except Exception:
                    continue
            continue
        if not hasattr(profil, field):
            continue
        try:
            setattr(profil, field, value)
        except Exception:
            # Stiller skip — defekter Fakt darf den Builder nicht killen.
            continue
