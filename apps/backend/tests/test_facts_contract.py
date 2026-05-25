"""P1 §9.9/§10 — Vertrags-Test: friert die P2-Schnittstelle (§6.7) ein.

P2 (Regel-Registry/derive()) baut ausschließlich gegen diese Signaturen. Bricht
einer dieser Tests, ist die P1↔P2-Schnittstelle verändert (Schnittstellen-Drift,
Risiko §12) — dann muss P2 mit-angepasst werden.
"""

from __future__ import annotations

import inspect
from datetime import datetime

from app.services import facts_service as fs
from app.services.facts_service import FactProvenance, Facts


def test_build_facts_is_the_single_read_source():
    # §6.7: Lesequelle ist build_facts (NICHT get_facts).
    assert hasattr(fs, "build_facts")
    assert not hasattr(fs, "get_facts")
    sig = inspect.signature(fs.build_facts)
    assert list(sig.parameters) == ["db", "org_id"]


def test_facts_is_dataclass_with_public_values():
    f = Facts(org_id=1)
    assert hasattr(f, "values") and isinstance(f.values, dict)
    assert hasattr(f, "_provenance") and isinstance(f._provenance, dict)


def test_facts_read_predicates_signatures():
    f = Facts(org_id=1, values={"staff.functions": ["qmb"], "leistung.aki": True})
    # f.get(key, default)
    assert f.get("missing", "d") == "d"
    # f.has(key) — exists-Prädikat (nicht get()!=None)
    f.values["nullable"] = None
    assert f.has("nullable") is True
    assert f.has("absent") is False
    # f.match(glob)
    assert f.match("staff.*") == {"staff.functions": ["qmb"]}
    # f.staff_with_function(fn) -> bool
    assert f.staff_with_function("qmb") is True
    assert isinstance(f.staff_with_function("x"), bool)
    # f.has_document(slot_key=…|template_id=…, released=True) -> bool
    assert isinstance(f.has_document(slot_key="x"), bool)
    assert isinstance(f.has_document(template_id="x", released=True), bool)
    # f.events(qb=None) -> list
    assert f.events() == []
    assert isinstance(f.events(qb="QB1"), list)


def test_provenance_signature_and_shape():
    f = Facts(org_id=1)
    assert f.provenance("missing") is None
    prov = FactProvenance(source="staff", confidence="explizit")
    f._provenance["k"] = prov
    got = f.provenance("k")
    assert got is prov
    # FactProvenance-Felder (§6.1)
    fields = {"source", "confidence", "source_ref_id", "reason", "valid_at"}
    assert fields.issubset(set(FactProvenance.__dataclass_fields__))


def test_has_document_signature_keyword_only():
    sig = inspect.signature(Facts.has_document)
    params = sig.parameters
    assert params["slot_key"].kind == inspect.Parameter.KEYWORD_ONLY
    assert params["template_id"].kind == inspect.Parameter.KEYWORD_ONLY
    assert params["released"].kind == inspect.Parameter.KEYWORD_ONLY
    assert params["released"].default is True


def test_apply_derived_facts_signature():
    sig = inspect.signature(fs.apply_derived_facts)
    assert list(sig.parameters) == ["db", "org_id", "derivations"]


def test_set_fact_signature_has_reason_and_confidence():
    sig = inspect.signature(fs.set_fact)
    params = sig.parameters
    assert params["source"].kind == inspect.Parameter.KEYWORD_ONLY
    assert params["confidence"].default == fs.EXPLIZIT
    assert "reason" in params and params["reason"].default is None
