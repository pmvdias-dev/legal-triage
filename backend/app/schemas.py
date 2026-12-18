from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["nda", "service_agreement", "court_filing", "compliance_report", "other"]


class Entities(BaseModel):
    parties: list[str] = []
    dates: list[str] = []
    amounts: list[str] = []
    governing_law: str | None = None


class Clause(BaseModel):
    topic: str
    quote: str
    location: str | None = None


class Extraction(BaseModel):
    is_legal_document: bool = True
    doc_type: DocType
    summary: str = Field(max_length=1500)
    entities: Entities = Field(default_factory=Entities)
    clauses_found: list[Clause] = []
    risk_flags: list[str] = []
    missing_information: list[str] = []
    confidence: float = Field(ge=0, le=1)


class ImageFindings(BaseModel):
    signed: bool | None = None
    signature_count: int | None = None
    date_visible: bool | None = None
    stamp_visible: bool | None = None
    annotations: list[str] = []
    legible: bool
    confidence: float = Field(ge=0, le=1)
    notes: str = ""


class Finding(BaseModel):
    statement: str
    source_doc_id: str | None = None         # playbook document used; None = taken from the contract itself
    contract_quote: str | None = None        # exact words from the uploaded document
    status: Literal["supported", "partially_supported", "not_covered"] = "supported"


class Draft(BaseModel):
    findings: list[Finding]
    not_covered: list[str] = []              # questions the playbook could not answer


class Escalation(BaseModel):
    reason: Literal["no_relevant_sources", "ungrounded_report", "out_of_scope"]
    note: str
    queries_tried: list[str] = []
    rejected_doc_ids: list[str] = []
    rejected_draft: dict | None = None       # evidence for the human only; never presented as the answer


class FinalReport(BaseModel):
    doc_type: str
    summary: str
    entities: Entities
    findings: list[Finding] = []
    sources_used: list[str] = []
    not_covered: list[str] = []
    missing_information: list[str] = []
    image_findings: ImageFindings | None = None
    recommendation: Literal["approve", "review", "escalate"]
    review_reasons: list[str] = []
    confidence: float
    routing: dict = {}
    escalation: Escalation | None = None


class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    comment: str = Field(default="", max_length=1000)
