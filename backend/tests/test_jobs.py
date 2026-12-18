import time
from app import jobs, storage


def test_run_job_success_and_failure(monkeypatch):
    storage.init_db()

    class FakeGraph:
        def stream(self, state, cfg, stream_mode):
            yield {"extract": {"extraction": {"summary": "s"}, "text": "SECRET"}}
            yield {"finalize": {"outcome": "needs_review", "review_reasons": ["r"],
                                "final_report": {"recommendation": "review", "confidence": 0.8}}}
    monkeypatch.setattr(jobs, "graph", FakeGraph())
    storage.create_job("ok1", "a.txt")
    jobs.EVENTS["ok1"] = []
    jobs.run_job("ok1", "a.txt", "text", None, None)
    assert storage.get_job("ok1")["status"] == "needs_review"
    evs = jobs.EVENTS["ok1"]
    assert evs[-1]["event"] == "complete" and "SECRET" not in str(evs)          # bulky text stripped

    class Boom:
        def stream(self, *a, **k):
            raise RuntimeError("secret internals")
    monkeypatch.setattr(jobs, "graph", Boom())
    storage.create_job("bad1", "a.txt")
    jobs.EVENTS["bad1"] = []
    jobs.run_job("bad1", "a.txt", "text", None, None)
    assert storage.get_job("bad1")["status"] == "failed"
    assert "secret internals" not in str(jobs.EVENTS["bad1"])                    # internals not leaked to the browser
