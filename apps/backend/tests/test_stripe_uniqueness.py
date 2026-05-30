"""Stripe-IDs partial UNIQUE-Indexe (Issue #220).

Zwei Orgs dürfen NICHT denselben stripe_customer_id / stripe_subscription_id
halten — sonst wird das Webhook-Routing (.first() im billing_service)
nondeterministisch. NULL-Werte (Orgs ohne Abo) bleiben erlaubt.
"""

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.organization import Organization


def test_duplicate_stripe_customer_id_raises(db_session):
    a = Organization(name="A", pruefteil="1a", stripe_customer_id="cus_dup")
    b = Organization(name="B", pruefteil="1a", stripe_customer_id="cus_dup")
    db_session.add_all([a, b])
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_duplicate_stripe_subscription_id_raises(db_session):
    a = Organization(name="A", pruefteil="1a", stripe_subscription_id="sub_dup")
    b = Organization(name="B", pruefteil="1a", stripe_subscription_id="sub_dup")
    db_session.add_all([a, b])
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_multiple_null_stripe_ids_allowed(db_session):
    """NULL bricht den partial-UNIQUE-Index nicht — Orgs ohne Abo sind Regel."""
    a = Organization(name="A", pruefteil="1a")
    b = Organization(name="B", pruefteil="1a")
    c = Organization(name="C", pruefteil="1b")
    db_session.add_all([a, b, c])
    db_session.commit()  # darf NICHT werfen
    assert a.id and b.id and c.id


def test_distinct_stripe_ids_allowed(db_session):
    a = Organization(
        name="A", pruefteil="1a",
        stripe_customer_id="cus_1", stripe_subscription_id="sub_1",
    )
    b = Organization(
        name="B", pruefteil="1a",
        stripe_customer_id="cus_2", stripe_subscription_id="sub_2",
    )
    db_session.add_all([a, b])
    db_session.commit()
    assert a.stripe_customer_id != b.stripe_customer_id
