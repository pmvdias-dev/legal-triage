from app import rules
from app.schemas import Entities, Extraction


def ext(**kw):
    base = dict(doc_type="nda", summary="plain mutual agreement", confidence=0.9,
                entities=Entities(parties=["A", "B"], dates=["2026-01-01"], governing_law="England"))
    base.update(kw)
    return Extraction(**base)


def test_high_risk_term_escalates():
    r = rules.route(ext(risk_flags=["Unlimited liability for supplier"]))
    assert r["routing_tag"] == "escalate"


def test_absent_breach_clause_is_not_high_risk():
    r = rules.route(ext(risk_flags=["No liquidated damages or breach consequences specified"]))
    assert r["routing_tag"] == "needs-review"          # still a flag, but not an escalation


def test_asserted_breach_still_escalates():
    assert rules.route(ext(risk_flags=["Material breach allows immediate termination"]))["routing_tag"] == "escalate"


def test_negation_after_term_does_not_cancel_it():
    assert rules.route(ext(risk_flags=["Auto-renews each year without any reminder"]))["routing_tag"] == "escalate"


def test_low_confidence_needs_review():
    r = rules.route(ext(confidence=0.5))
    assert r["routing_tag"] == "needs-review"


def test_clean_doc_auto_approved():
    r = rules.route(ext())
    assert r["routing_tag"] == "auto-approved"


def test_unsigned_image_forces_review():
    r = rules.route(ext(), {"signed": False})
    assert r["routing_tag"] == "needs-review"


def test_missing_fields():
    assert rules.missing_fields(ext(entities=Entities())) == ["parties", "dates", "governing_law"]


def test_confidence_drops_when_entities_missing():
    assert rules.adjust_confidence(0.9, ext(entities=Entities())) < 0.9
