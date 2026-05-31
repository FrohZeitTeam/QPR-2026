"""Atlas-Filter-Engine N1 (Issue #247).

Filtert die ~207 Master-Pflichten des Atlas auf jene, die für ein konkretes
Org-Profil im Geltungsbereich sind. Liefert eine deutlich kleinere Liste
(~60-100 für einen Standard-ambulant-Dienst), aus der die Inferenz-Engine (N2)
und das UI weiterarbeiten.
"""
from __future__ import annotations

from app.atlas.models import OrgProfil, Pflicht
from app.atlas.loader import AtlasRepository


class FilteredPflicht:
    """Pflicht + Match-Metadaten."""
    def __init__(self, pflicht: Pflicht, profil_unvollstaendig: bool = False):
        self.pflicht = pflicht
        self.profil_unvollstaendig = profil_unvollstaendig


class AtlasFilter:
    """Wendet pflicht.geltungsbereich-Match auf Org-Profil an."""

    def __init__(self, repo: AtlasRepository):
        self.repo = repo

    def matches(self, pflicht: Pflicht, profil: OrgProfil) -> tuple[bool, bool]:
        """Liefert (match, profil_unvollstaendig).
        profil_unvollstaendig=True heißt: ein für die Pflicht relevantes Feld
        ist im Profil leer/unbekannt — Pflicht wird inkludiert, aber markiert."""
        gb = pflicht.geltungsbereich
        unvollstaendig = False

        # rechtsform
        if gb.rechtsform and "alle" not in gb.rechtsform:
            if profil.rechtsform is None:
                unvollstaendig = True
            elif profil.rechtsform not in gb.rechtsform:
                return (False, False)

        # groesse
        ma_min = gb.groesse.get("min_beschaeftigte") if gb.groesse else None
        ma_max = gb.groesse.get("max_beschaeftigte") if gb.groesse else None
        if ma_min is not None or ma_max is not None:
            org_ma = profil.groesse_min_beschaeftigte
            if org_ma is None:
                unvollstaendig = True
            else:
                if ma_min is not None and org_ma < ma_min:
                    return (False, False)
                if ma_max is not None and org_ma > ma_max:
                    return (False, False)

        # branche (Schnittmenge)
        if gb.branche:
            if not profil.branche:
                unvollstaendig = True
            elif not set(profil.branche) & set(gb.branche):
                return (False, False)

        # bundesland
        if gb.bundesland and gb.bundesland != "alle":
            bls = gb.bundesland if isinstance(gb.bundesland, list) else [gb.bundesland]
            if "alle" not in bls:
                if not profil.bundesland:
                    unvollstaendig = True
                elif not set(profil.bundesland) & set(bls):
                    return (False, False)

        # leistung (Schnittmenge wenn gesetzt)
        if gb.leistung:
            if not profil.leistung:
                unvollstaendig = True
            elif not set(profil.leistung) & set(gb.leistung):
                return (False, False)

        return (True, unvollstaendig)

    def relevante_pflichten(self, profil: OrgProfil) -> list[FilteredPflicht]:
        """Liefert alle Pflichten (Master, keine Aliases), die für das Profil relevant sind."""
        out: list[FilteredPflicht] = []
        for p in self.repo.master_pflichten:
            ok, unvollstaendig = self.matches(p, profil)
            if ok:
                out.append(FilteredPflicht(p, unvollstaendig))
        return out
