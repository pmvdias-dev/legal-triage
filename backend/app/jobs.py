import threading
import time
from collections import OrderedDict

from . import storage
from .graph import graph, initial_state
from .llm import usage_var
from .logutil import log

EVENTS: "OrderedDict[str, list[dict]]" = OrderedDict()
MAX_TRACKED = 200


def _emit(job_id: str, event: str, data: dict) -> None:
    EVENTS.setdefault(job_id, []).append({"event": event, "data": data})


def slim(x):
    """Drop bulky/binary fields before sending state updates to the browser."""
    if isinstance(x, dict):
        return {k: slim(v) for k, v in x.items() if k not in ("text", "bytes", "image")}
    if isinstance(x, list):
        return [slim(v) for v in x]
    return x


def run_job(job_id: str, filename: str, text: str, image: bytes | None, image_ext: str | None) -> None:
    usage = {"in": 0, "out": 0, "calls": 0}
    usage_var.set(usage)
    state = initial_state(job_id, filename, text, image, image_ext)
    t0 = last = time.time()
    try:
        storage.update_job(job_id, status="running")
        for step in graph.stream(dict(state), {"recursion_limit": 50}, stream_mode="updates"):
            for node, out in step.items():
                state.update(out)
                now = time.time()
                log("node_done", job_id=job_id, node=node, ms=int((now - last) * 1000))
                last = now
                _emit(job_id, "node", {"node": node, "output": slim(out)})
        outcome = state["outcome"] or "failed"
        report = state["final_report"]
        storage.update_job(job_id, status=outcome, outcome=outcome,
                           recommendation=report["recommendation"] if report else None,
                           confidence=report["confidence"] if report else None,
                           review_reasons=state["review_reasons"], report=report, usage=usage)
        if report:
            storage.put_result(job_id, report)
        log("job_done", job_id=job_id, outcome=outcome, seconds=round(time.time() - t0, 1), **usage)
        _emit(job_id, "complete", {"job_id": job_id, "outcome": outcome})
    except Exception as e:                                           # never leak internals to the browser
        log("job_failed", level="ERROR", job_id=job_id, error=repr(e)[:500])
        storage.update_job(job_id, status="failed", error="Internal error while analysing the document", usage=usage)
        _emit(job_id, "error", {"message": "The analysis failed. Please retry or contact support.", "job_id": job_id})


def start_job(job_id: str, filename: str, text: str, image: bytes | None, image_ext: str | None) -> None:
    EVENTS[job_id] = []
    while len(EVENTS) > MAX_TRACKED:
        EVENTS.popitem(last=False)
    threading.Thread(target=run_job, args=(job_id, filename, text, image, image_ext), daemon=True).start()
