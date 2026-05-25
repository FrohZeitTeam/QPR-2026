"""Fall-/Plausibilitäts-Modelle (Projekt P3, R2) — tenant-scoped, pseudonym.

care_cases:                  versorgte Person (Fall-Ebene, pseudonym).
case_chain_links:            Wirksamkeits-Kette je Fall × QB-Aspekt × Kettenglied.
case_plausibility_findings:  vom Service abgeleitete Plausibilitäts-Befunde (Cache).

Datenschutzhinweis (DSGVO Art. 25): person_ref + alle Freitexte (note,
begruendung) enthalten AUSSCHLIESSLICH Pseudonyme (z. B. "Person 3") —
NIEMALS Klardaten (Namen, Geburtsdaten, IDs). Server-Validierung in den
Schemas (siehe app/schemas/case.py) + CHECK/Doc-Hinweis wie bei events.

Die Kette spiegelt qb2.md §0: Bedarf -> Planung -> Durchfuehrung -> Wirksamkeit
-> Nachsteuerung. P3 dupliziert KEINE Primärdaten — Belege hängen über
belegt_durch_event_id an den vorhandenen events/event_actions.
"""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

# Kanonische Enums (§6.1) — load-bearing, früh fixiert (P8 baut sein Mapping darauf).
_QB_KEYS = "('QB1','QB2','QB3','QB4','QB5')"
_GLIED_INTERN = "('bedarf','planung','durchfuehrung','wirksamkeit','nachsteuerung')"
_SIGNAL = "('stark','teil','offen','nz')"
_SIGNAL_STRANG = "('ergebnisqualitaet','schutz','info')"
_SCHWERE = "('hinweis','risiko','schwer')"
_CASE_STATUS = "('aktiv','archiviert')"
_PRUEFTEIL = "('1a','1b')"
_MOBILITAET = "('mobil','eingeschr','immobil')"
_KOGNITION = "('unauffaellig','leicht_mittel','schwer')"
_HKP_AUFWAND = "('keiner','gering','hoch')"


class CareCase(Base):
    """Eine versorgte Person (pseudonym), in eine Stichprobe einbeziehbar."""

    __tablename__ = "care_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    public_token: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, default=lambda: uuid4().hex, nullable=False
    )

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # '1a'/'1b' — steuert, welche QB-Kette gilt (1b hat kein QB3).
    pruefteil: Mapped[str] = mapped_column(String(4), nullable=False, default="1a")

    # PSEUDONYM — z. B. "Person 3". Niemals Klardaten (Name, Geburtsdatum etc.).
    person_ref: Mapped[str] = mapped_column(String(40), nullable=False)

    # Stichproben-Differenzierungsmerkmale (qpr-fachgrundlagen.md §3).
    mobilitaet: Mapped[str | None] = mapped_column(String(20), nullable=True)
    kognition: Mapped[str | None] = mapped_column(String(20), nullable=True)
    hkp_aufwand: Mapped[str | None] = mapped_column(String(20), nullable=True)

    in_musterstichprobe: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="aktiv")

    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(f"pruefteil IN {_PRUEFTEIL}", name="ck_care_case_pruefteil"),
        CheckConstraint(f"status IN {_CASE_STATUS}", name="ck_care_case_status"),
        CheckConstraint(
            f"mobilitaet IS NULL OR mobilitaet IN {_MOBILITAET}",
            name="ck_care_case_mobilitaet",
        ),
        CheckConstraint(
            f"kognition IS NULL OR kognition IN {_KOGNITION}",
            name="ck_care_case_kognition",
        ),
        CheckConstraint(
            f"hkp_aufwand IS NULL OR hkp_aufwand IN {_HKP_AUFWAND}",
            name="ck_care_case_hkp_aufwand",
        ),
        Index("ix_care_cases_org_status", "org_id", "status"),
    )


class CaseChainLink(Base):
    """Ein Kettenglied je Fall × QB-Aspekt (das Herzstück, §4.2)."""

    __tablename__ = "case_chain_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    case_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("care_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    qb_key: Mapped[str] = mapped_column(String(8), nullable=False)

    aspect_code: Mapped[str] = mapped_column(String(20), nullable=False)

    # Load-bearing für P8 (Halluzinations-Guard, §6.4b).
    item_code: Mapped[str | None] = mapped_column(String(20), nullable=True)

    glied: Mapped[str] = mapped_column(String(20), nullable=False)

    signal: Mapped[str] = mapped_column(String(10), nullable=False, default="offen")

    signal_strang: Mapped[str] = mapped_column(
        String(20), nullable=False, default="ergebnisqualitaet"
    )

    # Optionaler Beleg: event belegt z. B. Bedarf (Sturz); EventAction.result_text
    # belegt Nachsteuerung. SET NULL, damit ein gelöschtes Event den Link nicht reißt.
    belegt_durch_event_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )

    # Pseudonym-sichere Notiz — niemals Klardaten.
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(f"qb_key IN {_QB_KEYS}", name="ck_chain_qb_key"),
        CheckConstraint(f"glied IN {_GLIED_INTERN}", name="ck_chain_glied"),
        CheckConstraint(f"signal IN {_SIGNAL}", name="ck_chain_signal"),
        CheckConstraint(
            f"signal_strang IN {_SIGNAL_STRANG}", name="ck_chain_signal_strang"
        ),
        UniqueConstraint(
            "case_id", "aspect_code", "glied", name="uq_chain_case_aspect_glied"
        ),
        Index("ix_chain_case_qb", "case_id", "qb_key"),
        Index("ix_chain_org", "org_id"),
    )


class CasePlausibilityFinding(Base):
    """Abgeleiteter Plausibilitäts-Befund (Cache der Check-Ausgabe, §4.3).

    NICHT vom Nutzer geschrieben (außer ``vertretbar``-Quittung), sondern bei
    jeder Kettenänderung neu materialisiert.
    """

    __tablename__ = "case_plausibility_findings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    org_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    case_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("care_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Stabiler Slug aus PLAUSIBILITAETS_BEFUND (§6.1).
    regel_code: Mapped[str] = mapped_column(String(40), nullable=False)

    qb_key: Mapped[str] = mapped_column(String(8), nullable=False)
    aspect_code: Mapped[str] = mapped_column(String(20), nullable=False)

    # Für P8s quelle_item_code-Validierung; None, wenn nur auf Aspekt-Ebene.
    item_code: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # hinweis/risiko/schwer (schwer = D-Verdacht) — [FACHABNAHME].
    schwere: Mapped[str] = mapped_column(String(10), nullable=False)

    signal_strang: Mapped[str] = mapped_column(String(20), nullable=False)

    # Menschenlesbare Erklärung (Quelle der Prüferfrage für P8) — ohne PII.
    begruendung: Mapped[str] = mapped_column(Text, nullable=False)

    # Von Fachkraft quittierbar ("im Gespräch erklärbar") — DECKT NIE ZU (§6.3 Pkt 5).
    vertretbar: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(f"qb_key IN {_QB_KEYS}", name="ck_finding_qb_key"),
        CheckConstraint(f"schwere IN {_SCHWERE}", name="ck_finding_schwere"),
        CheckConstraint(
            f"signal_strang IN {_SIGNAL_STRANG}", name="ck_finding_signal_strang"
        ),
        Index("ix_finding_case", "case_id"),
    )
