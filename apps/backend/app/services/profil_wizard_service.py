"""Profil-Wizard-Service (Issue #251).

Brücke zwischen Pfad-Notation des profil-vocabulary.yaml ('org.btm_behandlung',
'rechtsform', 'groesse.min_beschaeftigte', 'org.bestehende_rollen.pdl') und
- dem OrgProfil-Pydantic-Modell (Feldnamen mit Unterstrichen)
- der OrgFact-Tabelle (fact_key='atlas.<feldname>' nach Konvention von
  org_profil_builder._overlay_org_facts).

Single Source der erlaubten Felder + Validierung der Werte.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.atlas.models import OrgProfil
from app.models.intake import OrgFact
from app.services.facts_service import set_fact
from app.services.org_profil_builder import build_org_profil_from_db


# ─── Vocabulary: Pfad-Notation ──────────────────────────────────────────────
#
# Diese Map ist die Single Source of Truth für die HTTP-API:
# - Keys = Pfad-Notation wie im profil-vocabulary.yaml (Inferenz-Engine matcht
#   gegen dieselben Pfade via OrgProfil.as_flat_dict()).
# - Werte = ("orgprofil_feld", typ, [erlaubte_werte_oder_None])
#
# Bei Erweiterung des Vocabularies hier ergänzen — sonst lehnt PUT die neuen
# Felder mit 422 ab.

# Pfad → (OrgProfil-Feldname, typ, optionale Werteliste)
PROFIL_FIELD_MAP: dict[str, tuple[str, str, list[Any] | None]] = {
    # geltungsbereich
    "rechtsform": ("rechtsform", "enum",
                   ["GmbH", "GbR", "Einzelunternehmen", "eG", "gAG", "gGmbH",
                    "UG", "AG", "OHG", "KG", "Verein", "Stiftung", "alle"]),
    "groesse.min_beschaeftigte": ("groesse_min_beschaeftigte", "int", None),
    "groesse.max_beschaeftigte": ("groesse_max_beschaeftigte", "int", None),
    "groesse.min_patienten": ("groesse_min_patienten", "int", None),
    "branche": ("branche", "enum_array",
                ["pflege-ambulant", "pflege-stationaer", "tagespflege",
                 "kurzzeitpflege", "intensivpflege-ambulant", "hospiz",
                 "betreutes-wohnen", "pflege-wg-§38a"]),
    "bundesland": ("bundesland", "enum_array",
                   ["BW", "BY", "BE", "BB", "HB", "HH", "HE", "MV", "NI",
                    "NW", "RP", "SL", "SN", "ST", "SH", "TH", "alle"]),
    "leistung": ("leistung", "enum_array",
                 ["sgb-xi", "sgb-v-haeusliche-krankenpflege",
                  "sgb-v-haushaltshilfe", "private-zahler",
                  "entlastungsleistungen-§45b", "tagespflege-§41",
                  "verhinderungspflege-§39", "kurzzeitpflege-§42"]),
    # operative org.-Felder (atomar)
    "org.btm_behandlung": ("org_btm_behandlung", "bool", None),
    "org.medizinprodukte_eigenbestand": ("org_medizinprodukte_eigenbestand", "bool", None),
    "org.dienst_kfz": ("org_dienst_kfz", "bool", None),
    "org.ausbildende_einrichtung": ("org_ausbildende_einrichtung", "bool", None),
    "org.auslandskraefte": ("org_auslandskraefte", "bool", None),
    "org.pflegesoftware": ("org_pflegesoftware", "string", None),
    "org.cloud_pflegesoftware": ("org_cloud_pflegesoftware", "bool", None),
    "org.standorte_anzahl": ("org_standorte_anzahl", "int", None),
    # Rollen-Bestand (dict-sub-keys)
    "org.bestehende_rollen.pdl": ("org_bestehende_rollen.pdl", "bool", None),
    "org.bestehende_rollen.stellv_pdl": ("org_bestehende_rollen.stellv_pdl", "bool", None),
    "org.bestehende_rollen.qmb": ("org_bestehende_rollen.qmb", "bool", None),
    "org.bestehende_rollen.dsb": ("org_bestehende_rollen.dsb", "bool", None),
    "org.bestehende_rollen.hygienebeauftragte": ("org_bestehende_rollen.hygienebeauftragte", "bool", None),
    "org.bestehende_rollen.sicherheitsbeauftragte": ("org_bestehende_rollen.sicherheitsbeauftragte", "bool", None),
    "org.bestehende_rollen.brandschutzhelfer_anzahl": ("org_bestehende_rollen.brandschutzhelfer_anzahl", "int", None),
    "org.bestehende_rollen.betriebsarzt": ("org_bestehende_rollen.betriebsarzt", "bool", None),
    "org.bestehende_rollen.fasi": ("org_bestehende_rollen.fasi", "bool", None),
    "org.bestehende_rollen.mp_beauftragte": ("org_bestehende_rollen.mp_beauftragte", "bool", None),
    # Anlass-Trigger
    "org.beschaeftigte_unter_18": ("org_beschaeftigte_unter_18", "bool", None),
    "org.schwangere_beschaeftigte": ("org_schwangere_beschaeftigte", "bool", None),
    "org.schwerbehinderte_beschaeftigte": ("org_schwerbehinderte_beschaeftigte", "bool", None),
    "org.tarifgebunden": ("org_tarifgebunden", "bool", None),
    "org.eigene_geschaeftsraeume": ("org_eigene_geschaeftsraeume", "bool", None),
    "org.biostoffe_schutzstufe_3_4": ("org_biostoffe_schutzstufe_3_4", "bool", None),
    "org.alleinarbeit": ("org_alleinarbeit", "bool", None),
    "org.bargeldannahme": ("org_bargeldannahme", "bool", None),
    "org.eigene_lebensmittelabgabe": ("org_eigene_lebensmittelabgabe", "bool", None),
    "org.kfz_personenbefoerderung": ("org_kfz_personenbefoerderung", "bool", None),
    "org.handytelefonie_dienstlich": ("org_handytelefonie_dienstlich", "bool", None),
}


def _fact_key_for_path(path: str) -> str:
    """Pfad-Notation → OrgFact.fact_key.

    Konvention im org_profil_builder._overlay_org_facts:
        fact_key='atlas.<orgprofil_feldname>' setzt OrgProfil.<orgprofil_feldname>.
    Für Sub-Dicts (rollen) nutzen wir 'atlas.org_bestehende_rollen.<key>' und
    laden das später als Ganzes wieder ein (siehe build_profil_read).
    """
    return f"atlas.{path}"


def _coerce_value(path: str, raw: Any) -> Any:
    """Wert auf den deklarierten Typ casten oder ValueError werfen."""
    spec = PROFIL_FIELD_MAP.get(path)
    if spec is None:
        raise KeyError(path)
    _, typ, erlaubt = spec

    if raw is None:
        return None

    if typ == "bool":
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, (int, str)):
            if str(raw).lower() in ("true", "1", "yes", "ja"):
                return True
            if str(raw).lower() in ("false", "0", "no", "nein"):
                return False
        raise ValueError(f"{path}: bool erwartet, erhielt {type(raw).__name__}")

    if typ == "int":
        try:
            return int(raw)
        except (TypeError, ValueError) as e:
            raise ValueError(f"{path}: int erwartet ({e})")

    if typ == "string":
        return str(raw) if raw is not None else None

    if typ == "enum":
        if not isinstance(raw, str):
            raise ValueError(f"{path}: enum (string) erwartet")
        if erlaubt is not None and raw not in erlaubt:
            raise ValueError(f"{path}: '{raw}' nicht in erlaubten Werten {erlaubt}")
        return raw

    if typ == "enum_array":
        if not isinstance(raw, list):
            raise ValueError(f"{path}: Liste erwartet")
        if erlaubt is not None:
            bad = [v for v in raw if v not in erlaubt]
            if bad:
                raise ValueError(f"{path}: {bad} nicht in erlaubten Werten {erlaubt}")
        return raw

    raise ValueError(f"{path}: unbekannter typ {typ}")


def build_profil_read(db: Session, org_id: int) -> dict[str, Any]:
    """Liefert OrgProfil als Dict + Liste explizit gesetzter Pfade.

    Default-Werte aus OrgProfil bleiben drin, aber `geantwortete_felder` listet
    die Pfade, für die ein OrgFact mit 'atlas.'-Prefix existiert (= User hat
    die Frage explizit beantwortet).
    """
    profil = build_org_profil_from_db(db, org_id)
    data = profil.model_dump()

    # Welche Pfade hat der User explizit gesetzt?
    rows = (
        db.query(OrgFact)
        .filter(OrgFact.org_id == org_id, OrgFact.fact_key.like("atlas.%"))
        .all()
    )
    geantwortet: list[str] = []
    for row in rows:
        # 'atlas.org_btm_behandlung' → wir suchen den Pfad in PROFIL_FIELD_MAP,
        # der auf diesen feldname (oder feldname.subkey) mapped.
        feld = row.fact_key[len("atlas."):]
        for path, (orgprofil_feld, _typ, _erlaubt) in PROFIL_FIELD_MAP.items():
            if orgprofil_feld == feld:
                geantwortet.append(path)
                break
            # Sub-dict-Variante: orgprofil_feld='org_bestehende_rollen.pdl',
            # stored fact_key kann auch 'atlas.org_bestehende_rollen.pdl' sein.
            if "." in orgprofil_feld and feld == orgprofil_feld:
                geantwortet.append(path)
                break

    data["geantwortete_felder"] = sorted(set(geantwortet))
    return data


def apply_profil_update(
    db: Session,
    org_id: int,
    felder: dict[str, Any],
    user_id: int | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Schreibt jeden Key als OrgFact ('atlas.<feldname>') und liefert Profil zurück.

    ATOMARITÄT (Review-Fix): Validierung läuft VOR Schreib-Operationen.
    Bei einem einzigen ungültigen Feld werden KEINE Werte persistiert — die
    UI bekommt 422 mit allen Fehlern, der DB-Zustand ist unverändert.

    AUDIT: jeder Update-Lauf erzeugt einen audit_logs-Eintrag mit den
    geänderten Pfaden (compliance-Trail: wer-hat-wann-was-erklärt).

    Returns:
        (profil_read_dict, geaenderte_pfade)

    Raises:
        ValueError mit allen Validierungs-Fehlern, BEVOR irgendetwas geschrieben wurde.
    """
    if not isinstance(felder, dict):
        raise ValueError("Body muss ein Objekt sein.")

    # ── Phase 1: Validierung (KEINE Schreibvorgänge) ──────────────────────────
    fehler: list[str] = []
    validated: list[tuple[str, str, Any]] = []  # (path, orgprofil_feld, coerced_value)

    for path, raw_value in felder.items():
        spec = PROFIL_FIELD_MAP.get(path)
        if spec is None:
            fehler.append(f"unbekanntes Feld: {path}")
            continue
        try:
            value = _coerce_value(path, raw_value)
        except ValueError as e:
            fehler.append(str(e))
            continue
        validated.append((path, spec[0], value))

    if fehler:
        # Atomarer Abbruch: nichts in der DB verändert.
        raise ValueError("; ".join(fehler))

    # ── Phase 2: Schreibvorgänge (nur wenn ALLE Felder valide) ────────────────
    geaendert: list[str] = []
    for path, orgprofil_feld, value in validated:
        fact_key = f"atlas.{orgprofil_feld}"
        set_fact(
            db,
            org_id=org_id,
            fact_key=fact_key,
            value=value,
            source="manuell",
            confidence="explizit",
            reason=f"Profil-Wizard (Issue #251) user_id={user_id}",
        )
        geaendert.append(path)

    # ── Phase 3: Audit-Log ────────────────────────────────────────────────────
    if geaendert:
        try:
            from app.services import audit_service
            audit_service.log(
                db,
                user_id=user_id,
                org_id=org_id,
                action="profil.update",
                entity_type="org_profil",
                entity_id=org_id,
                payload={"pfade": geaendert, "count": len(geaendert)},
            )
        except Exception:  # pragma: no cover — Audit darf den User-Flow nicht brechen
            import logging
            logging.getLogger(__name__).warning(
                "Audit-Log für profil.update fehlgeschlagen (user_id=%s, org_id=%s)",
                user_id, org_id,
            )

    profil = build_profil_read(db, org_id)
    return profil, geaendert
