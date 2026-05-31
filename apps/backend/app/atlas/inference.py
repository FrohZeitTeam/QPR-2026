"""Inferenz-Engine N2 (Issue #248).

Wendet pro Pflicht die inferenz-Regeln (Wenn-Dann) auf das Org-Profil an.
Erste passende Regel gewinnt. Liefert InferenceResult oder None (kein Match).

Bedingungs-Operatoren (alle aus profil-vocabulary.yaml):
    - Direktwert: feld == wert
    - {eq: x} / {neq: x}
    - {gte: N} / {lte: N} / {gt: N} / {lt: N}
    - {in: [...]} / {not_in: [...]}

ADR 0004 Grundprinzip 2: InferenceResult ist eine EMPFEHLUNG, nicht ein
harter Status. Override jederzeit möglich via org_pflicht_status-Tabelle.
"""
from __future__ import annotations

from typing import Any

from app.atlas.models import (
    InferenceResult, InferenzRegel, OrgProfil, Pflicht, StatusVorschlag,
)


class InferenceEngine:
    """Wendet pflicht.inferenz auf Org-Profil an."""

    def evaluate(self, pflicht: Pflicht, profil: OrgProfil) -> InferenceResult | None:
        """Erste passende Regel gewinnt. None wenn keine Regel matcht."""
        if not pflicht.inferenz:
            return None
        flat = profil.as_flat_dict()
        for idx, regel in enumerate(pflicht.inferenz):
            ok, unvollstaendig = self._match_regel(regel, flat)
            if ok:
                dann = regel.dann
                try:
                    status = StatusVorschlag(dann["status_vorschlag"])
                except (ValueError, KeyError):
                    continue  # ungültige Regel
                return InferenceResult(
                    pflicht_id=pflicht.id,
                    status_vorschlag=status,
                    begruendung=dann.get("begruendung", ""),
                    matched_regel_index=idx,
                    next_steps=list(dann.get("next_steps") or []),
                    review_in_monaten=dann.get("review_in_monaten"),
                    profil_unvollstaendig=unvollstaendig,
                )
        return None

    def _match_regel(self, regel: InferenzRegel, flat_profil: dict[str, Any]) -> tuple[bool, bool]:
        """Liefert (matched, profil_unvollstaendig).
        AND-Verknüpfung aller Bedingungen im wenn-Objekt."""
        unvollstaendig = False
        for feld_pfad, erwartung in regel.wenn.items():
            if feld_pfad not in flat_profil:
                unvollstaendig = True
                return (False, True)  # Profil-Lücke = kein Match
            actual = flat_profil[feld_pfad]
            if not self._compare(actual, erwartung):
                return (False, False)
        return (True, unvollstaendig)

    def _compare(self, actual: Any, expected: Any) -> bool:
        """Vergleich nach 8 Operatoren oder Direktwert."""
        if isinstance(expected, dict):
            # Operator-Objekt
            for op, val in expected.items():
                if not self._apply_op(actual, op, val):
                    return False
            return True
        # Direktwert
        if isinstance(actual, list) and not isinstance(expected, list):
            return expected in actual
        return actual == expected

    def _apply_op(self, actual: Any, op: str, val: Any) -> bool:
        if op == "eq":
            return self._compare(actual, val) if not isinstance(val, dict) else False
        if op == "neq":
            return not self._compare(actual, val) if not isinstance(val, dict) else True
        if op == "gte":
            try: return float(actual) >= float(val)
            except (TypeError, ValueError): return False
        if op == "lte":
            try: return float(actual) <= float(val)
            except (TypeError, ValueError): return False
        if op == "gt":
            try: return float(actual) > float(val)
            except (TypeError, ValueError): return False
        if op == "lt":
            try: return float(actual) < float(val)
            except (TypeError, ValueError): return False
        if op == "in":
            if isinstance(actual, list):
                return bool(set(actual) & set(val or []))
            return actual in (val or [])
        if op == "not_in":
            if isinstance(actual, list):
                return not (set(actual) & set(val or []))
            return actual not in (val or [])
        return False
