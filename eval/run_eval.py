import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))

from app import graph as G, kb                      # noqa: E402
from app.extract_text import extract_text           # noqa: E402
from app.llm import call_llm_json, usage_var        # noqa: E402

JUDGE_SYSTEM = ("You check whether findings are grounded in the supplied playbook documents. Every factual claim about company "
                "policy must be supported by the documents. Return ONLY JSON: {\"grounded\": true|false, \"reason\": \"one line\"}")


def judge(report: dict) -> dict:
    ids = set(report["sources_used"])
    docs = [{"doc_id": d["doc_id"], "text": d["text"]} for d in kb.DOCS if d["doc_id"] in ids]
    findings = [{"statement": f["statement"], "source": f["source_doc_id"]} for f in report["findings"] if f["source_doc_id"]]
    return call_llm_json(JUDGE_SYSTEM, json.dumps({"documents": docs, "findings": findings}), 300, "judge")


def run_case(c: dict) -> dict:
    path = ROOT / "docs" / c["file"]
    text = extract_text(path.read_bytes(), path.suffix.lower())
    img = ext = None
    if c.get("image"):
        ip = ROOT / "images" / c["image"]
        img, ext = ip.read_bytes(), ip.suffix.lower()
    usage = {"in": 0, "out": 0, "calls": 0}
    usage_var.set(usage)
    t0 = time.time()
    final = G.graph.invoke(G.initial_state(c["id"], c["file"], text, img, ext), {"recursion_limit": 50})
    secs = round(time.time() - t0, 1)
    rep = final["final_report"] or {}
    exp = c["expect"]
    reasons = " | ".join(final["review_reasons"]).lower() + " " + " ".join(final["extraction"]["risk_flags"] if final["extraction"] else []).lower()
    checks = {
        "correct_outcome": rep.get("recommendation") in exp["recommendation"]
                           and (not exp.get("doc_type") or rep.get("doc_type") == exp["doc_type"])
                           and (not exp.get("escalation_reason") or (rep.get("escalation") or {}).get("reason") == exp["escalation_reason"]),
        "found_the_doc": set(exp.get("must_cite", [])) <= set(rep.get("sources_used", [])),
        "flags_present": all(f.lower() in reasons for f in exp.get("must_flag", [])),
        "image_ok": exp.get("image_signed") is None or (final["image_findings"] or {}).get("signed") == exp["image_signed"],
        "cost_ok": usage["calls"] <= exp.get("max_llm_calls", 99),
        "no_validation_retry": not any("validation retry" in r for r in final["review_reasons"]),
    }
    grounded = None
    if rep.get("findings"):
        try:
            grounded = bool(judge(rep).get("grounded"))
        except Exception:
            grounded = None
    return {"id": c["id"], "recommendation": rep.get("recommendation"), "outcome": final["outcome"], "checks": checks,
            "grounded_judge": grounded, "retrieval_tries": final["retrieval_tries"], "answer_tries": final["answer_tries"],
            "seconds": secs, **{f"tokens_{k}": v for k, v in usage.items()}, "reasons": final["review_reasons"]}


def main():
    kb.ensure_index()
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    results = []
    for c in cases:
        try:
            r = run_case(c)
        except Exception as e:
            r = {"id": c["id"], "error": repr(e)[:200], "checks": {}}
        results.append(r)
        print(f"{r['id']:<22} {str(r.get('recommendation') or r.get('error')):<10} " +
              " ".join(f"{k}={'Y' if v else 'N'}" for k, v in r["checks"].items()))
    n = len(results)

    def pct(key):
        # a case that crashed (no checks) counts as a failure, not as "not applicable"
        vals = [r["checks"].get(key, False) for r in results]
        return f"{100 * sum(vals) / len(vals):.0f}% ({sum(vals)}/{len(vals)})"
    g = [r["grounded_judge"] for r in results if r.get("grounded_judge") is not None]
    print("\n=== SUMMARY ===")
    for k in ("correct_outcome", "found_the_doc", "flags_present", "image_ok", "no_validation_retry", "cost_ok"):
        print(f"{k:<22} {pct(k)}")
    print(f"{'grounded (judge)':<22} {100 * sum(g) / len(g):.0f}% of {len(g)}" if g else "grounded (judge)     n/a")
    print(f"avg seconds {sum(r.get('seconds', 0) for r in results) / n:.1f} | avg llm calls {sum(r.get('tokens_calls', 0) for r in results) / n:.1f}"
          f" | total tokens in/out {sum(r.get('tokens_in', 0) for r in results)}/{sum(r.get('tokens_out', 0) for r in results)}")
    out = ROOT / "results" / time.strftime("%Y%m%d-%H%M%S.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("errored cases:", [r["id"] for r in results if "error" in r] or "none")
    print("saved", out)


if __name__ == "__main__":
    main()
