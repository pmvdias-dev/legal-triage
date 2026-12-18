import re

from .schemas import Extraction

DEPARTMENT_MAP = {
    "nda": "Legal - Contracts", "service_agreement": "Legal - Contracts",
    "court_filing": "Litigation", "compliance_report": "Compliance", "other": "General Counsel",
}
CONFIDENTIAL_KEYWORDS = {"privileged", "attorney-client", "confidential", "non-disclosure",
                         "settlement", "sealed", "trade secret", "personal data", "iban"}
INTERNAL_KEYWORDS = {"draft", "internal", "agreement", "contract", "compliance", "policy"}
HIGH_RISK_TERMS = ("unlimited liability", "indemn", "penalt", "injunction",
                   "non-compete", "auto-renew", "breach", "deadline")
MANDATORY_FIELDS = ("parties", "dates", "governing_law")


def _has_any(text: str, words: set[str]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def classify_sensitivity(text: str, has_amounts: bool) -> str:
    t = text.lower()
    if _has_any(t, CONFIDENTIAL_KEYWORDS):
        return "confidential"
    if has_amounts or _has_any(t, INTERNAL_KEYWORDS):
        return "internal"
    return "public"


def adjust_confidence(score: float, e: Extraction) -> float:
    en = e.entities
    filled = sum(bool(x) for x in (en.parties, en.dates, en.amounts, en.governing_law))
    return round(min(max(score * (0.7 + 0.3 * filled / 4), 0.0), 1.0), 2)


_NEGATION = re.compile(r"\b(no|not|without|lacks?|lacking|missing|absent)\b")


def _high_risk(flag: str) -> bool:
    """A high-risk term counts only when it is asserted. 'No breach consequences specified' reports
    something absent, so a negation word shortly BEFORE the term cancels it. 'Auto-renews without notice'
    still counts, because the negation comes after the term."""
    f = flag.lower()
    for term in HIGH_RISK_TERMS:
        for m in re.finditer(re.escape(term), f):
            if not _NEGATION.search(f[max(0, m.start() - 40):m.start()]):
                return True
    return False


def routing_tag(sensitivity: str, confidence: float, risk_flags: list[str]) -> str:
    if any(_high_risk(f) for f in risk_flags) or (sensitivity == "confidential" and confidence < 0.7):
        return "escalate"
    if risk_flags or confidence < 0.7:
        return "needs-review"
    return "auto-approved"


def missing_fields(e: Extraction) -> list[str]:
    en = e.entities
    return [f for f in MANDATORY_FIELDS if not getattr(en, f)]


def route(e: Extraction, image_findings: dict | None = None) -> dict:
    flags = list(e.risk_flags)
    if image_findings and image_findings.get("signed") is False:
        flags.append("signature page appears unsigned")
    blob = f"{e.summary} {e.entities.model_dump_json()} {' '.join(flags)}"
    sens = classify_sensitivity(blob, bool(e.entities.amounts))
    conf = adjust_confidence(e.confidence, e)
    tag = routing_tag(sens, conf, flags)
    return {"department": DEPARTMENT_MAP.get(e.doc_type, "General Counsel"),
            "sensitivity": sens, "routing_tag": tag, "adjusted_confidence": conf}
