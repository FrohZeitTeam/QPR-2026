"""Schemas für die Atlas-Cockpit-Endpunkte (Issues #247 + #248 + #249 + #250 + #253 + #259 + #258 + Sprint-3-Inferenz-Trace)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


# Erlaubte Werte für status_repo.override(...) — synchron mit dem CHECK im
# Modell-Kommentar und dem Wertesatz der UI-Status-Dropdown.
StatusValue = Literal[
    "erforderlich",
    "erfuellt",
    "nicht-erforderlich",
    "anlassbezogen",
    "klaerung-noetig",
    "in-arbeit",
]


class PflichtMitStatus(BaseModel):
    """Eine vom Atlas gefilterte Pflicht inkl. (optionalem) Org-spezifischem Status."""

    id: str
    titel: str
    kategorie: str
    # Status aus org_pflicht_status, sofern bereits Inferenz/Override gelaufen.
    # None heißt: noch nie evaluiert (UI rendert dann z.B. "neu" oder "ausstehend").
    status: str | None = None
    # inferenz | manuell | dokument-import | ki-dialog | default | None
    status_quelle: str | None = None
    naechste_pruefung: date | None = None
    # True wenn AtlasFilter ein für die Pflicht relevantes Profil-Feld als leer
    # erkannt hat — UI kann dann gezielt zur Profil-Vervollständigung auffordern.
    profil_unvollstaendig: bool = False
    # Tier-Klassifikation aus scope/inventar.yaml (Issue #253). 'A' / 'B' / 'C'
    # oder None wenn nicht im Long-List-Inventar.
    tier: Literal["A", "B", "C"] | None = None
    # Begründung aus der letzten Inferenz-Engine-Antwort (Issue #259).
    # NUR befüllt wenn status_quelle == 'inferenz'. Sonst None.
    inferenz_begruendung: str | None = None
    # Verantwortliche Rollen aus pflicht.verantwortlich (Issue #261). Spiegelt
    # die YAML-Werte 1:1 (z.B. ['inhaber', 'pdl', 'qmb']). Frontend filtert
    # via OR: Pflicht matcht, wenn MINDESTENS eine aktive Rolle in der Liste
    # vorkommt. Spezial-Wert 'alle-mitarbeitende' matcht jeden Rollen-Chip
    # (alle sollen es sehen) — das macht das Frontend, nicht das Schema.
    verantwortlich: list[str] = Field(default_factory=list)


class OverrideRequest(BaseModel):
    """User-Override eines Pflicht-Status (Issue #259).

    pflicht_id muss aus dem aktiven Atlas-Repo stammen — sonst 422.
    grund ist optional, wird aber stark empfohlen (Audit-Trail).
    """

    pflicht_id: str = Field(min_length=1, max_length=120)
    status: StatusValue
    grund: str | None = Field(default=None, max_length=2000)


class StatusHistoryEntry(BaseModel):
    """Eine Zeile aus org_pflicht_status_history (Issue #259)."""

    id: int
    alt_status: str | None
    alt_status_quelle: str | None
    neu_status: str
    neu_status_quelle: str
    # User-Email statt opaker user_id — UI braucht "wer war's", nicht eine Zahl.
    # None wenn der ändernde User inzwischen gelöscht wurde (ON DELETE SET NULL).
    geaendert_durch: str | None
    grund: str | None
    geaendert_am: datetime


class InferenzRunResult(BaseModel):
    """Ergebnis-Summary eines Inferenz-Laufs für eine Org."""

    count_evaluated: int  # so viele Pflichten lieferte InferenceEngine ein Ergebnis
    count_upserted: int  # so viele neue/aktualisierte org_pflicht_status-Zeilen
    count_overrides_geschuetzt: int  # bestehende User-Overrides wurden NICHT überschrieben
    count_klaerung_noetig: int  # status_vorschlag = klaerung-noetig oder profil_unvollstaendig


class ComplianceScore(BaseModel):
    """Compliance-Score (Issue #249) — Org-Reife auf Basis Atlas-Filter + Status."""

    # null wenn keine bewertbare Pflicht (alle relevanten Pflichten haben neutralen
    # Status nicht-erforderlich/klaerung-noetig) — UI rendert dann „—" statt 0%.
    score_prozent: int | None = Field(default=None, ge=0, le=100)
    relevante_pflichten: int
    bewertbare_pflichten: int
    erfuellte_pflichten: int
    # status → count (z.B. {'erfuellt': 12, 'erforderlich': 4, 'offen': 47})
    status_verteilung: dict[str, int]
    branchen_median: int = Field(ge=0, le=100)
    # Klarer Mock-Marker für die UI — Issue #262 ersetzt mit 'benchmark_db'.
    # UI MUSS einen 'Orientierungswert'-Disclaimer rendern wenn Quelle = 'mock'.
    branchen_median_quelle: str = "mock"
    # 'nicht-bewertbar' | 'median' | 'besser-als-median-um-N-prozentpunkte' |
    # 'schlechter-als-median-um-N-prozentpunkte'
    vergleich: str


class CalendarEntryOut(BaseModel):
    """Ein Mahn-/Fälligkeits-Eintrag aus dem Auto-Generator (Issue #250)."""

    pflicht_id: str
    titel: str
    faellig_am: date
    mahn_typ: Literal["faellig", "30tage", "60tage", "90tage"]
    verantwortlich: list[str]


# ─── Issue #258: Pflicht-Detail-View ────────────────────────────────────────


class QuelleRead(BaseModel):
    """Quelle einer Pflicht (Spiegel von app.atlas.models.Quelle ohne 'extra')."""

    gesetz: str
    paragraph: str | None = None
    link: str
    abgerufen: date
    lokal_kopie: str | None = None
    fundstelle_in_quelle: str | None = None
    fassung: str | None = None


class NachweisRead(BaseModel):
    """Atlas-Nachweis-Block — bewusst optional, viele Pflichten haben null-Felder.

    extra='ignore' weil das Atlas-Schema neue Keys ergänzen darf (z.B.
    'format_optionen', 'aufbewahrung_quelle' in zukünftigen YAMLs), ohne
    dass dieser Endpoint mit 500 crashed."""

    model_config = ConfigDict(extra="ignore")

    typ: str | None = None
    format: str | None = None
    aufbewahrung_jahre: int | None = None


class PflichtInhaltRead(BaseModel):
    """Pflicht-Block aus dem Atlas (was, wer, wie oft, Nachweis)."""

    art: str
    beschreibung: str
    verantwortlich: list[str]
    frequenz: str
    erste_faelligkeit: str | None = None
    nachweis: NachweisRead | None = None


class SanktionRead(BaseModel):
    """Sanktion-Block — None heisst: keine Sanktion definiert (kein Bußgeld).

    extra='ignore' aus dem gleichen Atlas-Erweiterungs-Schutzgrund wie NachweisRead."""

    model_config = ConfigDict(extra="ignore")

    ordnungswidrigkeit: bool = False
    geldbusse_bis_eur: int | None = None
    freiheitsstrafe_bis_jahre: int | None = None
    rechtsgrundlage: str | None = None
    weitere_folgen: list[str] = Field(default_factory=list)


class GeltungsbereichRead(BaseModel):
    """Geltungsbereich — wer/wo ist die Pflicht überhaupt einschlägig."""

    rechtsform: list[str] = Field(default_factory=list)
    # Pydantic darf hier alle Schemas tolerieren — groesse ist immer
    # min/max/min_patienten als int, sonst leer.
    groesse: dict[str, int] = Field(default_factory=dict)
    branche: list[str] = Field(default_factory=list)
    # bundesland kann "alle" (str) ODER list[str] sein — wir bleiben weich.
    bundesland: str | list[str] = "alle"
    leistung: list[str] = Field(default_factory=list)


class CrossRefRead(BaseModel):
    """Aufgelöste Cross-Ref: id + Titel der referenzierten Pflicht.

    titel ist '[unbekannt]' wenn der Verweis im Atlas nicht (mehr) auflösbar
    ist — graceful degradation, kein 500 wegen defektem YAML.
    """

    id: str
    titel: str


class AbhaengigkeitenRead(BaseModel):
    """Resolved Abhängigkeiten — IDs + Titel statt nackter IDs."""

    setzt_voraus: list[CrossRefRead] = Field(default_factory=list)
    ersetzt: list[CrossRefRead] = Field(default_factory=list)


class MdQprAspektRead(BaseModel):
    """MD-QPR-Aspekt — wenn vorhanden, sind beide Listen optional befüllt."""

    betrifft: list[str] = Field(default_factory=list)
    pruefteil: list[str] = Field(default_factory=list)


class TemplateRead(BaseModel):
    """Ein im Atlas hinterlegtes Template (Atlas-Template-File-Infrastructure).

    download_url ist relativ zum Backend-Root und braucht Auth wie der Rest
    des Atlas-Tabs (Inhaber/QMB). format ist 'html' | 'pdf' | 'docx'; UI rendert
    den Download-Button mit passender Beschriftung.
    """

    model_config = ConfigDict(extra="ignore")

    kind: str
    format: str
    titel: str
    download_url: str
    last_review: str | None = None


class GeneratorVorlageRead(BaseModel):
    """Generator-Vorlage aus der kuratierten Pflicht-Map (A7).

    template_key referenziert app.services.document_generator; das Frontend
    verlinkt damit in den Generator auf /dokumente.
    """

    template_key: str
    titel: str


class PflichtDetailRead(BaseModel):
    """Volle Atlas-Sicht einer Pflicht + Org-Status (Issue #258).

    Wird vom Drawer im Cockpit gelesen, um Quelle, Sanktion, Cross-Refs etc.
    anzuzeigen. Status-Felder spiegeln PflichtMitStatus — der Drawer braucht
    ein einheitliches Schema, kein zweites Roundtrip.
    """

    # Identität + Klassifikation (wie PflichtMitStatus)
    id: str
    titel: str
    kategorie: str
    tier: Literal["A", "B", "C"] | None = None
    tags: list[str] = Field(default_factory=list)

    # Atlas-Sicht
    quelle: QuelleRead
    pflicht: PflichtInhaltRead
    sanktion: SanktionRead | None = None
    geltungsbereich: GeltungsbereichRead
    cross_refs: list[CrossRefRead] = Field(default_factory=list)
    abhaengigkeiten: AbhaengigkeitenRead = Field(default_factory=AbhaengigkeitenRead)
    md_qpr_aspekt: MdQprAspektRead | None = None
    recherche_notiz: str | None = None

    # Cross-Link Atlas ↔ Readiness (Phase A): optionale Liste von Readiness-
    # QB-Item-Codes (z.B. ["5.2.1"]), die diese Atlas-Pflicht referenzieren.
    # Wird im PflichtDetail-Drawer als "Im Readiness ansehen"-Pill gerendert
    # und in der InlinePflichtCard als Sub-Zeile. Leere Liste = kein Mapping
    # gepflegt — UI rendert nichts.
    readiness_qb_refs: list[str] = Field(default_factory=list)

    # Org-Status (wie PflichtMitStatus)
    status: str | None = None
    status_quelle: str | None = None
    naechste_pruefung: date | None = None
    ueberschrieben_durch_email: str | None = None
    inferenz_begruendung: str | None = None

    # Atlas-Template-File-Infrastructure: leere Liste wenn keine Vorlage
    # gepflegt — UI zeigt dann "Vorlagen werden gepflegt …".
    templates: list[TemplateRead] = Field(default_factory=list)

    # Radar Stufe 1: Datum der letzten Verifikation gegen die Primärquelle
    # (validierung.datum aus dem Atlas) — das Roh-Verdikt bleibt bewusst intern.
    verifiziert_am: str | None = None

    # A7 (atlas_template_map): kuratierte Generator-Vorlagen, deren Erzeugnis
    # diese Pflicht (mit) belegt — UI rendert "Im Generator erstellen"-CTAs.
    generator_vorlagen: list[GeneratorVorlageRead] = Field(default_factory=list)
    # "extern" = Nachweis stammt zwingend von Dritten (Upload-CTA statt Stub),
    # "nicht-sinnvoll" = Rechtsgrundlagen-Wissen ohne eigenes Dokument,
    # None = Vorlage(n) vorhanden oder ehrliche Luecke.
    vorlagen_hinweis: Literal["extern", "nicht-sinnvoll"] | None = None


# ─── Sprint 3: Inferenz-Trace (Admin-Debug-Modus) ────────────────────────────


class InferenzTraceWennFeld(BaseModel):
    """Ein einzelnes wenn-Feld einer Inferenz-Regel — pro Feld eine Zeile im
    Debug-Drawer. ``ok`` zeigt, ob die Teilbedingung griff (alle muessen
    griffen damit die Regel matched)."""

    feld: str
    profil_wert: Any = None
    vergleich: str
    atlas_wert: Any = None
    ok: bool


class InferenzTraceRead(BaseModel):
    """Volles Inferenz-Trace einer Pflicht fuer den Admin-Debug-Modus.

    Liefert (a) welche Regel gematcht hat, (b) wie jede wenn-Bedingung
    konkret aufgeloest wurde (Profil-Wert vs. Atlas-Wert) und (c) welche
    Profil-Felder fehlen, sodass die Inferenz unsicher ist.

    ``matched_rule_index`` und ``status_vorschlag`` sind None, wenn KEINE
    Regel matched — dann zeigt das UI "Inferenz hat nicht gegriffen" und
    listet die ``profil_unvollstaendig_felder``."""

    pflicht_id: str
    status_vorschlag: str | None = None
    begruendung: str
    matched_rule_index: int | None = None
    matched_wenn_fields: list[InferenzTraceWennFeld] = Field(default_factory=list)
    profil_unvollstaendig_felder: list[str] = Field(default_factory=list)
