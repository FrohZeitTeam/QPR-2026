"""Tarif-/Tier-Modell und Feature-Capabilities (Phase 5 — Pricing/Packaging).

Geschäftsmodell: EIN Tarif (80 €/Monat, flat pro Dienst), 14 Tage kostenlos testen.
KEIN dauerhaft kostenloser Tarif (Entscheidung 25.5.2026). Nach Trial-Ablauf greift
die require_usable_org-Sperre (402); der frühere „free/Diagnose"-Capability-Satz bleibt
nur als interne Anzeige-/Fallback-Stufe, wird aber NICHT als kostenloses Angebot beworben.

Capability-Stufen (intern, fürs UI-Gating — kein Verkaufstarif mehr):
  - free       Diagnose: Readiness-Check, Ampel, Lückenliste (interne Basisstufe)
  - basis      + eigene Dokumente einbinden, Slot-Coverage, Prüfungsmappe, Ereignislog
  - pro        + Dokumenten-Generator (sauber, Word), Versionierung/Lenkung, Dual-Use
  - integration + Pflegesoftware-Import, Multi-Standort, AVV-Premium

Die historischen Tarifwerte 'demo'/'trial'/'pilot' bilden den Trial-/Demo-Zustand
ab: voller Funktionsumfang zum Testen, aber generierte Dokumente nur mit
Wasserzeichen (org_is_demo). Sie zählen NICHT als bezahltes Abo
(require_usable_org-Sperre nach Trial-Ablauf bleibt).

Hinweis: Server-seitiges Hard-Gating folgt heute weiterhin der bewährten
demo/paid-Logik (org_is_demo + require_usable_org). Die Capabilities hier dienen
(a) der Anzeige/UI-Steuerung im Frontend und (b) als zentrale, erweiterbare
Quelle für künftiges, feingranulares Gating.
"""

from __future__ import annotations

# Capability-Konstanten
CAP_DIAGNOSE = "diagnose"          # Readiness-Check/Ampel/Lückenliste
CAP_MAPPE = "mappe"               # Upload, Slot-Coverage, Prüfungsmappe-ZIP
CAP_EVENTS = "events"             # Ereignis-/Risikolog
CAP_GENERATOR = "generator"       # Dokumenten-Generator (saubere Ausgabe)
CAP_WORD_EXPORT = "word_export"   # DOCX-Export
CAP_DUAL_USE = "dual_use"         # Aushang/Karte/Formular-Varianten
CAP_VERSIONING = "versioning"     # Versionierung/Dokumentenlenkung
CAP_INTEGRATION = "integration"   # Bestandssystem-Import
CAP_MULTI_SITE = "multi_site"     # Mehr-Standort/Mandanten

_DIAGNOSE = {CAP_DIAGNOSE}
_BASIS = _DIAGNOSE | {CAP_MAPPE, CAP_EVENTS}
_PRO = _BASIS | {CAP_GENERATOR, CAP_WORD_EXPORT, CAP_DUAL_USE, CAP_VERSIONING}
# Multi-Zugang (199 €, Träger-Bündel #100): voller Pro-Umfang + Mehr-Standort.
_MULTI = _PRO | {CAP_MULTI_SITE}
_INTEGRATION = _MULTI | {CAP_INTEGRATION}

TIER_CAPABILITIES: dict[str, set[str]] = {
    "free": _DIAGNOSE,
    "basis": _BASIS,
    "pro": _PRO,
    "multi": _MULTI,
    "integration": _INTEGRATION,
}

TIER_LABELS: dict[str, str] = {
    "free": "Diagnose",
    "basis": "Basis",
    "pro": "Pro",
    "multi": "Multi-Zugang",
    "integration": "Integration",
}

# Trial/Demo-Tarife: zum Testen voller Funktionsumfang (UI), aber kein bezahltes Abo.
_TRIAL_TIERS = {"demo", "trial", "pilot"}


def normalize_tier(subscription_tier: str | None) -> str:
    """Bildet den DB-subscription_tier auf einen Pricing-Tier ab."""
    t = (subscription_tier or "").lower()
    # Träger-Standort (#100): Feature-Umfang = Multi (das Hard-Gate läuft separat
    # über das Träger-Abo in require_usable_org).
    if t == "standort":
        return "multi"
    if t in TIER_CAPABILITIES:
        return t
    if t in _TRIAL_TIERS:
        # Trial: zeigt im UI den vollen (Pro-)Umfang als Vorschau
        return "trial"
    return "free"


def capabilities_for(subscription_tier: str | None) -> list[str]:
    """Capabilities eines Tarifs. Trial-Tarife sehen den Pro-Umfang (Vorschau)."""
    t = normalize_tier(subscription_tier)
    if t == "trial":
        caps = _PRO
    else:
        caps = TIER_CAPABILITIES.get(t, _DIAGNOSE)
    return sorted(caps)


def has_capability(subscription_tier: str | None, capability: str) -> bool:
    return capability in capabilities_for(subscription_tier)


# Bezahlte Tarife, die Mehr-Standort/Träger-Bündel erlauben (Multi-Abo).
_PAID_MULTI_TIERS = {"multi", "integration"}


def is_paid_multi(subscription_tier: str | None) -> bool:
    """True, wenn der Tarif ein BEZAHLTES Multi-Standort-Abo ist (Träger-Bündel).
    Trial-Vorschau zählt NICHT (kein echtes Abo, das Standorte trägt)."""
    return (subscription_tier or "").lower() in _PAID_MULTI_TIERS
