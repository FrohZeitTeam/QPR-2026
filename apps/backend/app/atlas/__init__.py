"""qm-research-Atlas-Integration für das QM-Cockpit.

Lädt Pflicht-YAMLs + Profil-Vocabulary aus dem versionierten qm-research-Repo
und stellt Atlas-Filter (N1) + Inferenz-Engine (N2) für die Onboarding-Engine
bereit. Siehe Issues #245-#248 und ADR 0004 in qm-research.

Module:
    loader     — YAML-Parser, In-Memory-Repo, Schema-Validierung beim Boot
    models     — Pydantic-Modelle für Pflicht + Profil-Vocabulary
    filter     — N1 Atlas-Filter-Engine (geltungsbereich-Matching)
    inference  — N2 Inferenz-Engine (wendet pflicht.inferenz auf Org-Profil an)
"""

from app.atlas.models import OrgProfil, Pflicht, InferenceResult, StatusVorschlag
from app.atlas.loader import load_atlas, AtlasRepository, TemplateInfo
from app.atlas.filter import AtlasFilter
from app.atlas.inference import InferenceEngine

__all__ = [
    "OrgProfil", "Pflicht", "InferenceResult", "StatusVorschlag",
    "load_atlas", "AtlasRepository", "TemplateInfo",
    "AtlasFilter", "InferenceEngine",
]
