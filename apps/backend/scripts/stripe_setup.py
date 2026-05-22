"""Einmaliges Stripe-Setup: Produkt + Monats-Preis (80 €) anlegen.

Voraussetzung: STRIPE_SECRET_KEY ist gesetzt (Test- oder Live-Key).
Ausführen (idempotent — sucht vorhandenes Produkt per Name):

    docker exec -e STRIPE_SECRET_KEY=sk_test_... qpr_backend_prod \
        python -m scripts.stripe_setup

Gibt die Price-ID aus → in infra/prod/.env als STRIPE_PRICE_ID eintragen,
dann Backend neu starten.
"""

from __future__ import annotations

from app.core.settings import settings

PRODUCT_NAME = "QPR-2026"
PRICE_EUR = 80


def main() -> None:
    if not settings.stripe_secret_key:
        raise SystemExit("STRIPE_SECRET_KEY ist nicht gesetzt.")
    import stripe

    stripe.api_key = settings.stripe_secret_key

    # Produkt suchen oder anlegen
    products = stripe.Product.search(query=f"name:'{PRODUCT_NAME}'")
    product = products["data"][0] if products["data"] else stripe.Product.create(
        name=PRODUCT_NAME,
        description="QPR-2026 — Vorbereitung auf die MD-Qualitätsprüfung (alle Funktionen).",
    )
    print(f"Produkt: {product['id']} ({product['name']})")

    # Monats-Preis suchen oder anlegen
    prices = stripe.Price.list(product=product["id"], active=True, limit=100)
    monthly = next(
        (
            p for p in prices["data"]
            if p.get("recurring", {}).get("interval") == "month"
            and p.get("unit_amount") == PRICE_EUR * 100
            and p.get("currency") == "eur"
        ),
        None,
    )
    if monthly is None:
        monthly = stripe.Price.create(
            product=product["id"],
            currency="eur",
            unit_amount=PRICE_EUR * 100,
            recurring={"interval": "month"},
            nickname="QPR-2026 Monatsabo",
        )
        print("Preis NEU angelegt.")
    else:
        print("Preis bereits vorhanden.")

    print("\n→ In infra/prod/.env eintragen:")
    print(f"STRIPE_PRICE_ID={monthly['id']}")


if __name__ == "__main__":
    main()
