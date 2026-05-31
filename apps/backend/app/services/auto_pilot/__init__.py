"""Auto-Pilot-Routinen (Issue #273).

Sammelpaket fuer wiederkehrende QM-Aufgaben, die das Backend selbststaendig
abarbeitet. Jeder Job-Typ hat ein eigenes Modul mit ``run_for_org``.
"""
from app.services.auto_pilot import dguv_aushaenge, scheduler, weiterbildungs_tracker

__all__ = ["dguv_aushaenge", "scheduler", "weiterbildungs_tracker"]
