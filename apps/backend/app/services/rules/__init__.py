"""rules — deklarative Regel-Registry (P2 §6).

Submodule:
- ``catalog_codes`` — Code↔Taxonomie-Reconciliation (Single Source).
- ``edges``         — deklarative FactEdge-Liste (EDGES).
- ``inference``     — InferenceRule-Registry (INFERENCE_RULES) + Referenz-Regeln.
- ``engine``        — rules_engine.evaluate(facts, catalog) -> RuleResult.
"""

from __future__ import annotations
