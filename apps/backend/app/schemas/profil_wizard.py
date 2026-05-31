"""Schemas für den Profil-First-Wizard (Issue #251).

Lese-Schema spiegelt OrgProfil + Liste der explizit gesetzten Felder (vs. Defaults).
Schreib-Schema akzeptiert eine flache Dict-Map mit Pfad-Notation als Keys
('org.btm_behandlung', 'rechtsform', 'org.bestehende_rollen.pdl', ...).
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel


class ProfilFelderRead(BaseModel):
    """Vollständiges Org-Profil + Liste der explizit gesetzten Felder.

    geantwortete_felder enthält Pfad-Keys (z.B. 'org.btm_behandlung') aller
    Felder, für die ein OrgFact mit Prefix 'atlas.' existiert — alles andere
    sind Defaults aus profil-vocabulary.yaml.
    """

    model_config = ConfigDict(extra="allow")

    # geltungsbereich-Spiegelung (OrgProfil)
    rechtsform: str | None = None
    groesse_min_beschaeftigte: int | None = None
    groesse_max_beschaeftigte: int | None = None
    groesse_min_patienten: int | None = None
    branche: list[str] = Field(default_factory=list)
    bundesland: list[str] = Field(default_factory=list)
    leistung: list[str] = Field(default_factory=list)

    # Operative org.-Felder
    org_btm_behandlung: bool = False
    org_medizinprodukte_eigenbestand: bool = False
    org_dienst_kfz: bool = True
    org_ausbildende_einrichtung: bool = False
    org_auslandskraefte: bool = False
    org_pflegesoftware: str | None = None
    org_cloud_pflegesoftware: bool = True
    org_standorte_anzahl: int = 1

    # Rollen-Bestand (Sub-Dict, key = rollen-key, value = bool/int)
    org_bestehende_rollen: dict[str, bool | int] = Field(default_factory=dict)

    # Anlass-Trigger
    org_beschaeftigte_unter_18: bool = False
    org_schwangere_beschaeftigte: bool = False
    org_schwerbehinderte_beschaeftigte: bool = False
    org_tarifgebunden: bool = False
    org_eigene_geschaeftsraeume: bool = True
    org_biostoffe_schutzstufe_3_4: bool = False
    org_alleinarbeit: bool = True
    org_bargeldannahme: bool = False
    org_eigene_lebensmittelabgabe: bool = False
    org_kfz_personenbefoerderung: bool = False
    org_handytelefonie_dienstlich: bool = True

    # Wizard-State
    geantwortete_felder: list[str] = Field(default_factory=list)


class ProfilFelderUpdate(RootModel[dict[str, Any]]):
    """Partielles Update mit Pfad-Notation als Keys.

    Beispiel:
        {
          "rechtsform": "GmbH",
          "branche": ["pflege-ambulant"],
          "org.btm_behandlung": true,
          "org.bestehende_rollen.pdl": true,
          "groesse.min_beschaeftigte": 12
        }

    Erlaubte Keys werden serverseitig gegen das Profil-Vokabular validiert.
    Unbekannte Keys → 422.
    """

    root: dict[str, Any] = Field(default_factory=dict)


class ProfilFelderUpdateResult(BaseModel):
    """Antwort auf PUT /profil — vollständiges Profil + Liste der geänderten Felder."""

    profil: ProfilFelderRead
    geaenderte_felder: list[str]
