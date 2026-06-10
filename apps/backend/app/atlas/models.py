"""Pydantic-Modelle für den Compliance-Atlas.

Stand der Implementation: Skelett (Issue #246). Vor dem ersten Produktiv-Einsatz
müssen die Modelle vollständig aus qm-research/pflichten/_schema.json v0.2.0
generiert oder gepflegt werden (datamodel-code-generator empfohlen).
"""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


# ─── Enums ────────────────────────────────────────────────────────────────────

class StatusVorschlag(str, Enum):
    ERFORDERLICH = "erforderlich"
    VERMUTLICH_ERFORDERLICH = "vermutlich-erforderlich"
    NICHT_ERFORDERLICH = "nicht-erforderlich"
    ANLASSBEZOGEN_SPAETER = "anlassbezogen-spaeter"
    KLAERUNG_NOETIG = "klaerung-noetig"


class PflichtArt(str, Enum):
    NACHWEIS = "nachweis"
    AUSHANG = "aushang"
    SCHULUNG = "schulung"
    PROTOKOLL = "protokoll"
    DOKUMENTATION = "dokumentation"
    BESTELLUNG = "bestellung"
    MELDUNG = "meldung"
    BEGEHUNG = "begehung"
    PRUEFUNG = "pruefung"
    KONZEPT = "konzept"
    VERFAHRENSANWEISUNG = "verfahrensanweisung"


# ─── Atlas-Modelle (lesen YAMLs aus qm-research) ──────────────────────────────

class Quelle(BaseModel):
    model_config = ConfigDict(extra="ignore")
    gesetz: str
    paragraph: str | None = None
    link: str
    abgerufen: date
    lokal_kopie: str | None = None
    fundstelle_in_quelle: str | None = None
    # Radar Stufe 1 (Plan §3.5): zitierfaehige Fassungs-Angabe in Prosa —
    # im Atlas fuer alle Pflichten gepflegt, kundensichtbar im Quelle-&-Stand-Block.
    fassung: str | None = None


class Geltungsbereich(BaseModel):
    model_config = ConfigDict(extra="ignore")
    rechtsform: list[str] = Field(default_factory=list)
    groesse: dict[str, int] = Field(default_factory=dict)
    branche: list[str]
    bundesland: str | list[str] = "alle"
    leistung: list[str] | None = None


class PflichtInhalt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    art: PflichtArt
    beschreibung: str
    verantwortlich: list[str]
    frequenz: str
    erste_faelligkeit: str | None = None
    nachweis: dict[str, Any] | None = None


class InferenzRegel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    wenn: dict[str, Any]
    dann: dict[str, Any]


class Pflicht(BaseModel):
    """Eine Pflicht aus dem qm-research-Atlas."""
    model_config = ConfigDict(extra="allow")  # Atlas-Schema kann mehr Felder haben

    id: str
    titel: str
    kategorie: str
    quelle: Quelle
    geltungsbereich: Geltungsbereich
    pflicht: PflichtInhalt
    inferenz: list[InferenzRegel] = Field(default_factory=list)
    alias_of: str | None = None
    cross_refs: list[str] | None = None


# ─── Org-Profil (Input für N1 + N2) ───────────────────────────────────────────

class OrgProfil(BaseModel):
    """Stammdaten-Profil einer Org. Felder spiegeln scope/profil-vocabulary.yaml.

    Wird im Onboarding (Issue #251) befüllt. Atlas-Filter (N1) + Inferenz-Engine
    (N2) nutzen dieses Modell als Single Source of Truth.
    """
    model_config = ConfigDict(extra="allow")

    # geltungsbereich-Spiegelung
    rechtsform: str | None = None
    groesse_min_beschaeftigte: int | None = None
    groesse_max_beschaeftigte: int | None = None
    groesse_min_patienten: int | None = None
    branche: list[str] = Field(default_factory=list)
    bundesland: list[str] = Field(default_factory=list)
    leistung: list[str] = Field(default_factory=list)

    # Operative org.-Felder (vollständige Liste siehe profil-vocabulary.yaml)
    org_btm_behandlung: bool = False
    org_medizinprodukte_eigenbestand: bool = False
    org_dienst_kfz: bool = True
    org_ausbildende_einrichtung: bool = False
    org_auslandskraefte: bool = False
    org_pflegesoftware: str | None = None
    org_cloud_pflegesoftware: bool = True
    org_standorte_anzahl: int = 1

    # Rollen-Bestand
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

    def as_flat_dict(self) -> dict[str, Any]:
        """Liefert Profil als flaches Dict mit den Pfad-Keys des Vocabularies
        ('groesse.min_beschaeftigte', 'org.btm_behandlung', ...).
        Wird vom Inferenz-Engine genutzt zum Bedingungs-Matching."""
        out: dict[str, Any] = {}
        if self.rechtsform is not None:
            out["rechtsform"] = self.rechtsform
        if self.groesse_min_beschaeftigte is not None:
            out["groesse.min_beschaeftigte"] = self.groesse_min_beschaeftigte
        if self.groesse_max_beschaeftigte is not None:
            out["groesse.max_beschaeftigte"] = self.groesse_max_beschaeftigte
        if self.groesse_min_patienten is not None:
            out["groesse.min_patienten"] = self.groesse_min_patienten
        out["branche"] = self.branche
        out["bundesland"] = self.bundesland
        out["leistung"] = self.leistung
        # Operativ
        for field_name in self.model_fields:
            if field_name.startswith("org_"):
                dotted = "org." + field_name[len("org_"):]
                out[dotted] = getattr(self, field_name)
        # Rollen separat (sub-keys)
        for k, v in self.org_bestehende_rollen.items():
            out[f"org.bestehende_rollen.{k}"] = v
        return out


# ─── Inferenz-Ergebnis ────────────────────────────────────────────────────────

class InferenceResult(BaseModel):
    """Ergebnis der N2-Engine: pro Pflicht ein Status-Vorschlag mit Quelle.

    WICHTIG (ADR 0004 Grundprinzip 2): Das ist eine EMPFEHLUNG, kein harter
    Status. User kann jederzeit overriden — siehe org_pflicht_status-Tabelle
    (Issue #246) Feld ueberschrieben_durch.
    """
    pflicht_id: str
    status_vorschlag: StatusVorschlag
    begruendung: str
    matched_regel_index: int  # 0-basiert, welche inferenz-Regel matchte
    next_steps: list[str] = Field(default_factory=list)
    review_in_monaten: int | None = None
    profil_unvollstaendig: bool = False  # True wenn Felder im Profil fehlten
