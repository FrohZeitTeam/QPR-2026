# apps/backend/app/atlas — qm-research-Atlas-Integration

**Status:** Skelett (Issues #245-#248). Foundation für QM-Cockpit-Onboarding 2.0.

## Architektur (ADR 0004)

```
┌──────────────────────────────────────────────────────────────────┐
│  qm-research-Repo (versionierter Atlas)                          │
│  ├── pflichten/*.yaml      (~221 YAMLs, 207 unique Master)        │
│  ├── pflichten/_schema.json v0.2.0                                │
│  └── scope/profil-vocabulary.yaml v0.1.0                          │
└──────────────────────────┬───────────────────────────────────────┘
                           │ git-Submodule oder Build-Pull (#245)
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  apps/backend/atlas/  (Mount-Point)                              │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  app.atlas (dieses Modul)                                        │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────────────┐      │
│  │ loader.py   │ → │ models.py    │ ← │ filter.py (N1)   │      │
│  │ AtlasRepo   │   │ Pflicht      │   │ AtlasFilter      │      │
│  └─────────────┘   │ OrgProfil    │   └──────────────────┘      │
│                    │ Inference... │            │                 │
│                    └──────────────┘            ▼                 │
│                                       ┌──────────────────┐       │
│                                       │ inference.py (N2)│       │
│                                       │ InferenceEngine  │       │
│                                       └──────────────────┘       │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  org_pflicht_status-DB-Tabelle (Issue #246)                      │
│  pro (org_id, pflicht_id): status, status_quelle, override, ...  │
└──────────────────────────────────────────────────────────────────┘
                           ▲
                           │
┌──────────────────────────┴───────────────────────────────────────┐
│  Onboarding-UI + Cockpit-UI (Issues #251-#262)                   │
└──────────────────────────────────────────────────────────────────┘
```

## Verwendung

```python
from app.atlas import load_atlas, AtlasFilter, InferenceEngine, OrgProfil

# Boot
repo = load_atlas()  # liest apps/backend/atlas/ (qm-research-Submodule)
filter_engine = AtlasFilter(repo)
inference = InferenceEngine()

# Onboarding-Flow
profil = OrgProfil(
    rechtsform="GmbH",
    groesse_min_beschaeftigte=25,
    branche=["pflege-ambulant"],
    bundesland=["NW"],
    leistung=["sgb-xi", "sgb-v-haeusliche-krankenpflege"],
    org_btm_behandlung=True,
)

# N1: relevante Pflichten
relevante = filter_engine.relevante_pflichten(profil)
print(f"{len(relevante)} relevante Pflichten von {len(repo.master_pflichten)} im Atlas")

# N2: Inferenz-Vorschläge
for fp in relevante:
    result = inference.evaluate(fp.pflicht, profil)
    if result:
        print(f"{fp.pflicht.id}: {result.status_vorschlag.value} — {result.begruendung[:60]}")
```

## Tests

```bash
cd apps/backend
pytest tests/atlas/ -v
```

Tests laufen ohne Atlas-Submodule (synthetische Pflichten). Volle Integration-Tests
mit echtem qm-research-Atlas: erst nach Issue #245.

## Was fehlt (Roadmap)

- **Issue #245**: Atlas-Submodule echt mounten + CI `atlas-sync`-Workflow
- **Issue #246**: `org_pflicht_status`-Tabelle + Audit-Trail (Override-History)
- **Issue #247**: Filter-Engine produktiv mit echten Atlas-YAMLs testen (Persona-Profile)
- **Issue #248**: Inferenz-Engine produktiv testen, Vocabulary-Violation-Reporting
- **Issue #249**: Compliance-Score (% erfüllt, Branchen-Median)
- **Issue #250**: Calendar-Auto-Generation aus `frequenz`-Feld

Siehe [Epic #280](https://github.com/FrohZeitTeam/QPR-2026/issues/280) für die volle
Phase-5-Roadmap.
