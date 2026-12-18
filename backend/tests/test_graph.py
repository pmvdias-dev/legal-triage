import pytest
from app import graph as G

TEXT = ("This agreement contains an automatic renewal clause. The Supplier liability is unlimited. " * 5)
EXT = {"is_legal_document": True, "doc_type": "service_agreement", "summary": "Service agreement with auto renewal.",
       "entities": {"parties": ["A", "B"], "dates": ["2026-01-01"], "amounts": [], "governing_law": "England"},
       "clauses_found": [{"topic": "auto_renewal", "quote": "automatic renewal clause", "location": "1"}],
       "risk_flags": [], "missing_information": [], "confidence": 0.9}
DOC_A = {"doc_id": "auto-renewal", "text": "Auto renewal rules", "score": 0.5}
DOC_B = {"doc_id": "payment-terms", "text": "Payment rules", "score": 0.4}
GRADE_NONE = {"verdicts": [{"doc_id": "auto-renewal", "useful": False, "why": "x"}], "feedback": "try other words"}
GRADE_OK = {"verdicts": [{"doc_id": "auto-renewal", "useful": True, "why": "rules"}], "feedback": ""}
DRAFT_OK = {"findings": [{"statement": "Renewal needs a 60 day reminder", "source_doc_id": "auto-renewal",
                          "contract_quote": "automatic renewal clause", "status": "supported"}], "not_covered": []}
DRAFT_BAD = {"findings": [{"statement": "Invented rule", "source_doc_id": "auto-renewal", "contract_quote": None, "status": "supported"}],
             "not_covered": []}
GROUND_OK = {"claims": [{"claim": "c", "supported": True, "doc_id": "auto-renewal"}], "feedback": ""}
GROUND_BAD = {"claims": [{"claim": "Invented rule", "supported": False, "doc_id": "auto-renewal"}], "feedback": "remove it"}
QUERY = {"query": "renewal", "reason": "r"}


class Script:
    """Replaces call_llm_json: returns scripted answers per node name, in order (last one repeats)."""
    def __init__(self, **by_who):
        self.by, self.n, self.calls = by_who, {}, []

    def __call__(self, system, user, max_tokens, who, images=None):
        self.calls.append(who)
        i = self.n.get(who, 0)
        self.n[who] = i + 1
        v = self.by[who]
        return v[min(i, len(v) - 1)] if isinstance(v, list) else v


@pytest.fixture
def run(monkeypatch):
    def _run(script, search_results, text=TEXT):
        searches = []
        monkeypatch.setattr(G, "call_llm_json", script)
        monkeypatch.setattr(G, "run_tool_agent", lambda *a, **k: ([{"tool": "get_routing_metadata", "input": {}, "output": {}}], "done"))
        monkeypatch.setattr(G.kb, "search", lambda q, k=None: (searches.append(q), search_results.pop(0) if search_results else [])[1])
        final = G.graph.invoke(G.initial_state("j1", "f.txt", text), {"recursion_limit": 50})
        return final, searches
    return _run


def test_happy_path(run):
    s = Script(extract=EXT, write_query=QUERY, grade_docs=GRADE_OK, draft=DRAFT_OK, check_grounded=GROUND_OK)
    final, searches = run(s, [[DOC_A]])
    assert final["outcome"] in ("completed", "needs_review")
    assert final["final_report"]["sources_used"] == ["auto-renewal"]
    assert final["retrieval_tries"] == 1 and final["answer_tries"] == 1


def test_retrieval_loop_rewrites_query_then_succeeds(run):
    s = Script(extract=EXT, write_query=[{"query": "q1", "reason": ""}, {"query": "q2", "reason": ""}],
               grade_docs=[GRADE_NONE, GRADE_OK], draft=DRAFT_OK, check_grounded=GROUND_OK)
    final, searches = run(s, [[DOC_A], [DOC_A]])
    assert searches == ["q1", "q2"] and final["retrieval_tries"] == 2 and final["query_history"] == ["q1", "q2"]


def test_no_sources_escalates_after_exactly_two_searches_and_never_drafts(run):
    s = Script(extract=EXT, write_query=QUERY, grade_docs=GRADE_NONE, draft=DRAFT_OK, check_grounded=GROUND_OK)
    final, _ = run(s, [[DOC_A], [DOC_A]])
    assert final["outcome"] == "escalated" and final["final_report"]["escalation"]["reason"] == "no_relevant_sources"
    assert final["retrieval_tries"] == 2 and "draft" not in s.calls


def test_ungrounded_twice_escalates_and_draft_is_evidence_only(run):
    s = Script(extract=EXT, write_query=QUERY, grade_docs=GRADE_OK, draft=DRAFT_BAD, check_grounded=GROUND_BAD)
    final, _ = run(s, [[DOC_A]])
    rep = final["final_report"]
    assert final["outcome"] == "escalated" and rep["escalation"]["reason"] == "ungrounded_report"
    assert final["answer_tries"] == 2 and rep["findings"] == [] and rep["escalation"]["rejected_draft"] is not None


def test_fabricated_quote_is_caught_by_python_check(run):
    bad_quote = {"findings": [{"statement": "x", "source_doc_id": "auto-renewal", "contract_quote": "words never in the contract", "status": "supported"}], "not_covered": []}
    s = Script(extract=EXT, write_query=QUERY, grade_docs=GRADE_OK, draft=[bad_quote, DRAFT_OK], check_grounded=GROUND_OK)
    final, _ = run(s, [[DOC_A]])
    assert final["answer_tries"] == 2 and final["grounded"] is True      # second draft fixed it


def test_out_of_scope_skips_retrieval(run):
    s = Script(extract={**EXT, "is_legal_document": False})
    final, searches = run(s, [])
    assert final["final_report"]["escalation"]["reason"] == "out_of_scope"
    assert searches == [] and s.calls == ["extract"]


def test_invalid_extraction_twice_fails_cleanly(run):
    s = Script(extract={"doc_type": "poem"})
    final, _ = run(s, [])
    assert final["outcome"] == "failed" and final["final_report"] is None


def test_missing_information_forces_review(run):
    s = Script(extract={**EXT, "missing_information": ["governing law"]}, write_query=QUERY,
               grade_docs=GRADE_OK, draft=DRAFT_OK, check_grounded=GROUND_OK)
    final, _ = run(s, [[DOC_A]])
    assert final["final_report"]["recommendation"] in ("review", "escalate")
    assert any("missing information" in r for r in final["review_reasons"])
