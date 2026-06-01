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

    # ── Sprint 3: Inferenz-Trace (Debug-Modus fuer Admin) ─────────────────
    def evaluate_single(
        self,
        pflicht: Pflicht,
        profil: OrgProfil,
        *,
        trace: bool = False,
    ) -> dict[str, Any] | InferenceResult | None:
        """Wertet die Inferenz fuer eine einzelne Pflicht aus.

        Ohne ``trace=True`` verhaelt sich die Methode wie ``evaluate`` und
        liefert ``InferenceResult | None``. Mit ``trace=True`` wird das volle
        Trace-Objekt zurueckgegeben, das im Admin-Debug-Modus zeigt, WIE die
        Inferenz-Engine zu ihrer Empfehlung kam:

        * ``status_vorschlag`` — Resultat (oder None bei No-Match)
        * ``begruendung``      — Klartext-Begruendung der Regel
        * ``matched_rule_index`` — 0-basierter Index der matchenden Regel
                                  (None wenn keine Regel griff)
        * ``matched_wenn_fields`` — Liste der wenn-Bedingungen mit
              ``{feld, profil_wert, vergleich, atlas_wert, ok}``
        * ``profil_unvollstaendig_felder`` — Liste der wenn-Felder, die im
              Profil ueberhaupt nicht gesetzt sind (sprich: ohne diese
              Daten kann die Regel nicht entscheiden).

        Das Trace-Objekt ist bewusst stabil — UI/Tests lesen die fixen Keys.
        """
        if not trace:
            return self.evaluate(pflicht, profil)

        flat = profil.as_flat_dict()
        # Profil-Luecken sammeln wir UEBER ALLE Regeln hinweg, damit der
        # Admin sieht, welche Felder ueberhaupt fuer diese Pflicht gepflegt
        # werden muessen — nicht nur die der ersten "fast"-matchenden Regel.
        unvollstaendig_felder: list[str] = []
        for regel in pflicht.inferenz or []:
            for feld_pfad in regel.wenn.keys():
                if feld_pfad not in flat and feld_pfad not in unvollstaendig_felder:
                    unvollstaendig_felder.append(feld_pfad)

        if not pflicht.inferenz:
            return {
                "pflicht_id": pflicht.id,
                "status_vorschlag": None,
                "begruendung": "Keine Inferenz-Regeln im Atlas hinterlegt.",
                "matched_rule_index": None,
                "matched_wenn_fields": [],
                "profil_unvollstaendig_felder": [],
            }

        for idx, regel in enumerate(pflicht.inferenz):
            ok, _unvollstaendig = self._match_regel(regel, flat)
            if not ok:
                continue
            dann = regel.dann
            try:
                status = StatusVorschlag(dann["status_vorschlag"])
            except (ValueError, KeyError):
                continue
            # Trace pro wenn-Feld der gematchten Regel
            matched_fields = [
                self._trace_wenn_feld(feld, erwartung, flat)
                for feld, erwartung in regel.wenn.items()
            ]
            return {
                "pflicht_id": pflicht.id,
                "status_vorschlag": status.value,
                "begruendung": dann.get("begruendung", ""),
                "matched_rule_index": idx,
                "matched_wenn_fields": matched_fields,
                "profil_unvollstaendig_felder": unvollstaendig_felder,
            }

        # Keine Regel hat gematcht
        return {
            "pflicht_id": pflicht.id,
            "status_vorschlag": None,
            "begruendung": "Keine Inferenz-Regel hat fuer das aktuelle Profil gegriffen.",
            "matched_rule_index": None,
            "matched_wenn_fields": [],
            "profil_unvollstaendig_felder": unvollstaendig_felder,
        }

    def _trace_wenn_feld(
        self,
        feld: str,
        erwartung: Any,
        flat_profil: dict[str, Any],
    ) -> dict[str, Any]:
        """Erzeugt einen Trace-Eintrag fuer ein einzelnes wenn-Feld."""
        profil_wert = flat_profil.get(feld)
        if isinstance(erwartung, dict) and erwartung:
            # Operator-Form: {gte: 21} → vergleich='gte', atlas_wert=21
            op, val = next(iter(erwartung.items()))
            vergleich = op
            atlas_wert = val
        else:
            vergleich = "eq"
            atlas_wert = erwartung
        ok = (
            feld in flat_profil
            and self._compare(profil_wert, erwartung)
        )
        return {
            "feld": feld,
            "profil_wert": profil_wert,
            "vergleich": vergleich,
            "atlas_wert": atlas_wert,
            "ok": ok,
        }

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
