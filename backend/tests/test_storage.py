from app import storage


def test_job_lifecycle():
    storage.init_db()
    storage.create_job("j1", "a.txt")
    storage.update_job("j1", status="needs_review", recommendation="review", review_reasons=["x"], report={"a": 1})
    j = storage.get_job("j1")
    assert j["status"] == "needs_review" and j["review_reasons"] == ["x"] and j["report"] == {"a": 1}
    assert "j1" in [x["id"] for x in storage.list_jobs(["needs_review"], unreviewed_only=True)]   # DB is shared across tests
    storage.set_review("j1", "approved", "ok")
    assert "j1" not in [x["id"] for x in storage.list_jobs(["needs_review"], unreviewed_only=True)]


def test_unknown_column_refused():
    import pytest
    with pytest.raises(ValueError):
        storage.update_job("j1", **{"status; DROP TABLE jobs": "x"})
