"""catalog_codes — Code↔Taxonomie-Reconciliation (P2 §4.2, Single Source).

Querschnitt-Befund 1 (Master-Synthese §9): die im Code verstreuten Sub-Codes
(`item_template_map`, `staff_qualification_check`, EDGES/Regeln) verwenden
QB-Codes, die NICHT 1:1 der aktiven YAML-Taxonomie entsprechen — und die über
Prüfteile KOLLIDIEREN (z. B. „QB3.x" ist in 1a eine ärztlich-verordnete
HKP-/AKI-/pHKP-Frage, in 1b dagegen QM & Hygiene). Dieses Modul ist die EINZIGE
Quelle, gegen die EDGES/Regeln/Maps strukturell validiert werden.

Reine Funktionen, kein DB/IO. `resolve_item(pruefteil, code)` muss JEDEN im Code
referenzierten (pruefteil, code) auflösen (Auflösungs-Test, AK 9) — sonst greifen
Gating/Auto-Befüllung ins Leere.
"""

from __future__ import annotations

from dataclasses import dataclass

# ── Prüfteile ─────────────────────────────────────────────────────────────────
PRUEFTEIL_1A = "1a"
PRUEFTEIL_1B = "1b"
_PRUEFTEILE = (PRUEFTEIL_1A, PRUEFTEIL_1B)


@dataclass(frozen=True)
class ItemRef:
    """Aufgelöste, kanonische Identität eines Codes je Prüfteil.

    ``kind`` = "qb" | "aspect" | "item" — die Granularität des Codes
    (QB-Wurzel / Aspekt QBx.y / Prüfpunkt QBx.y.z).
    ``qb_key`` = die führende QB-Wurzel (QB1..QB5).
    ``aspect_code`` = QBx.y, falls der Code (mind.) Aspekt-Granularität hat.
    ``special`` = "aki"|"phkp"|"qm_hygiene"|… falls der Code ein Sonderfall ist.
    """

    pruefteil: str
    code: str
    kind: str
    qb_key: str
    aspect_code: str | None
    special: str | None = None


# Kanonische Sonderfall-Aspekte je Prüfteil (Master-Synthese §9). Bildet die
# code-konventionellen Aspekt-Codes auf einen sprechenden Sonderfall-Namen ab.
#   - 1a QB3.2 = außerklinische Intensivpflege (AKI), QB3.3 = pHKP
#     (Code-Konvention; im YAML als Items unter QB3).
#   - 1b QB3   = „QM & Hygiene" (binär) — NICHT QB4/QB5 wie in 1a.
CANONICAL_ASPECTS: dict[str, dict[str, str]] = {
    PRUEFTEIL_1A: {
        "QB3.2": "aki",
        "QB3.3": "phkp",
    },
    PRUEFTEIL_1B: {
        "QB3": "qm_hygiene",
    },
}

# Gültige QB-Wurzeln je Prüfteil (aktive Taxonomie). 1a kennt QB1–QB5,
# 1b kennt QB1–QB3 (QB3 = QM & Hygiene). Quelle: Master-Synthese §9.
_VALID_QB: dict[str, frozenset[str]] = {
    PRUEFTEIL_1A: frozenset({"QB1", "QB2", "QB3", "QB4", "QB5"}),
    PRUEFTEIL_1B: frozenset({"QB1", "QB2", "QB3"}),
}


def _split(code: str) -> list[str]:
    return [p for p in code.split(".") if p != ""]


def qb_root(code: str) -> str:
    """Führende QB-Wurzel eines Codes (z. B. ``QB3.2.1`` → ``QB3``)."""
    parts = _split(code)
    return parts[0] if parts else code


def aspect_of(code: str) -> str | None:
    """Aspekt-Code QBx.y eines Codes, falls vorhanden (sonst None bei QB-Wurzel)."""
    parts = _split(code)
    if len(parts) >= 2:
        return f"{parts[0]}.{parts[1]}"
    return None


def is_special_aspect(pruefteil: str, aspect_code: str) -> str | None:
    """Sonderfall-Name eines Aspekt-Codes je Prüfteil, sonst None.

    Gibt z. B. für (1a, "QB3.2") → "aki", (1b, "QB3") → "qm_hygiene".
    """
    return CANONICAL_ASPECTS.get(pruefteil, {}).get(aspect_code)


def resolve_item(pruefteil: str, item_code: str) -> ItemRef:
    """Löst einen (pruefteil, code) auf seine kanonische Identität auf.

    Akzeptiert QB-Wurzeln (``QB3``), Aspekte (``QB3.2``), Items (``QB3.2.1``) und
    Glob-Targets (``QB2.5.*`` → wie der zugrunde liegende Aspekt). Wirft
    ``ValueError`` bei unbekanntem Prüfteil oder QB-Wurzel außerhalb der aktiven
    Taxonomie (so schlägt der Auflösungs-Test bei „toten" Codes an, AK 9).
    """
    if pruefteil not in _PRUEFTEILE:
        raise ValueError(f"Unbekannter Prüfteil: {pruefteil!r}")

    # Glob-Suffix für die Auflösung entfernen (QB2.5.* → QB2.5).
    base = item_code[:-2] if item_code.endswith(".*") else item_code
    parts = _split(base)
    if not parts or not parts[0].startswith("QB"):
        raise ValueError(f"Kein gültiger QB-Code: {item_code!r} ({pruefteil})")

    qb = parts[0]
    if qb not in _VALID_QB[pruefteil]:
        raise ValueError(
            f"QB-Wurzel {qb!r} existiert nicht in Prüfteil {pruefteil!r} "
            f"(aktive Taxonomie: {sorted(_VALID_QB[pruefteil])})"
        )

    aspect = aspect_of(base)
    # Sonderfall: erst auf Aspekt-Ebene prüfen, dann (1b QB3) auf QB-Ebene.
    special = None
    if aspect is not None:
        special = is_special_aspect(pruefteil, aspect)
    if special is None:
        special = is_special_aspect(pruefteil, qb)

    if len(parts) >= 3:
        kind = "item"
    elif len(parts) == 2:
        kind = "aspect"
    else:
        kind = "qb"

    return ItemRef(
        pruefteil=pruefteil,
        code=item_code,
        kind=kind,
        qb_key=qb,
        aspect_code=aspect,
        special=special,
    )


def can_resolve(pruefteil: str, item_code: str) -> bool:
    """True, wenn ``resolve_item`` den Code auflösen kann (ohne ValueError)."""
    try:
        resolve_item(pruefteil, item_code)
        return True
    except ValueError:
        return False
