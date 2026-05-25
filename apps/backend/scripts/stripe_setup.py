"""Stripe-Setup: Produkt(e) + Monatspreis(e) anlegen (idempotent).

Voraussetzung: STRIPE_SECRET_KEY ist gesetzt (Test- oder Live-Key).

    # nur Multi-Zugang (199 €) anlegen (Default — Einzelpreis existiert bereits):
    docker exec -i qpr_backend_prod python -m scripts.stripe_setup multi
    # beide:
    docker exec -i qpr_backend_prod python -m scripts.stripe_setup all

Gibt die jeweilige Price-ID aus → in infra/prod/.env eintragen
(STRIPE_PRICE_ID bzw. STRIPE_PRICE_ID_MULTI), dann Backend neu starten.
"""

from __future__ import annotations

import sys

from app.core.settings import settings

# key → (Produktname, Beschreibung, Preis €, Env-Variable)
PRODUCTS = {
    "single": (
        "QPR-2026",
        "QPR-2026 — Vorbereitung auf die MD-Qualitätsprüfung (alle Funktionen).",
        80, "STRIPE_PRICE_ID",
    ),
    "multi": (
        "QPR-2026 Multi-Zugang",
        "QPR-2026 Multi-Zugang — ein Konto, unbegrenzt Standorte (Träger-Bündel).",
        199, "STRIPE_PRICE_ID_MULTI",
    ),
}


def ensure_price(stripe, name: str, description: str, eur: int, nickname: str):
    products = stripe.Product.search(query=f"name:'{name}'")
    product = products["data"][0] if products["data"] else stripe.Product.create(
        name=name, description=description,
    )
    prices = stripe.Price.list(product=product["id"], active=True, limit=100)
    monthly = next(
        (
            p for p in prices["data"]
            if p.get("recurring", {}).get("interval") == "month"
            and p.get("unit_amount") == eur * 100
            and p.get("currency") == "eur"
        ),
        None,
    )
    created = monthly is None
    if monthly is None:
        monthly = stripe.Price.create(
            product=product["id"], currency="eur", unit_amount=eur * 100,
            recurring={"interval": "month"}, nickname=nickname,
        )
    return product, monthly, created


def main() -> None:
    if not settings.stripe_secret_key:
        raise SystemExit("STRIPE_SECRET_KEY ist nicht gesetzt.")
    import stripe

    stripe.api_key = settings.stripe_secret_key

    which = sys.argv[1] if len(sys.argv) > 1 else "multi"  # Default: nur Multi
    keys = list(PRODUCTS) if which == "all" else [which]
    if any(k not in PRODUCTS for k in keys):
        raise SystemExit("Argument: single | multi | all")

    print("\n→ In infra/prod/.env eintragen:")
    for k in keys:
        name, desc, eur, envvar = PRODUCTS[k]
        product, price, created = ensure_price(stripe, name, desc, eur, f"{name} Monatsabo")
        print(f"# {name} ({eur} €): {'NEU angelegt' if created else 'bereits vorhanden'}")
        print(f"{envvar}={price['id']}")


if __name__ == "__main__":
    main()
