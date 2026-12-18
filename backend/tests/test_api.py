import pytest
from fastapi.testclient import TestClient

from app import jobs, kb, storage
from app.main import app

TEXT = ("This Mutual Non-Disclosure Agreement is made between Alpha Ltd and Beta Ltd. " * 6).encode()


@pytest.fixture
def client(monkeypatch):
    storage.init_db()
    monkeypatch.setattr(kb, "is_ready", lambda: True)
    monkeypatch.setattr(jobs, "start_job", lambda *a, **k: None)
    return TestClient(app)                      # no 'with': lifespan (index build) is skipped


def post(client, name, data, ctype="text/plain", **extra):
    return client.post("/api/jobs", files={"document": (name, data, ctype), **extra})


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_valid_upload_creates_job(client):
    r = post(client, "nda.txt", TEXT)
    assert r.status_code == 200
    j = client.get(f"/api/jobs/{r.json()['job_id']}").json()
    assert j["status"] == "queued" and j["filename"] == "nda.txt"


@pytest.mark.parametrize("name,data,status", [
    ("virus.exe", b"MZ" + b"0" * 300, 415),
    ("fake.pdf", b"this is not a pdf" * 20, 415),
    ("empty.txt", b"", 422),
    ("short.txt", b"too short", 422),
])
def test_bad_uploads(client, name, data, status):
    r = post(client, name, data)
    assert r.status_code == status and "error" in r.json()


def test_too_large(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    assert post(client, "a.txt", b"x" * 5).status_code == 413


def test_503_when_index_not_ready(client, monkeypatch):
    monkeypatch.setattr(kb, "is_ready", lambda: False)
    assert post(client, "nda.txt", TEXT).status_code == 503


def test_unknown_job_404(client):
    assert client.get("/api/jobs/nope").status_code == 404


def test_review_flow(client):
    jid = post(client, "nda.txt", TEXT).json()["job_id"]
    storage.update_job(jid, status="needs_review")
    assert client.post(f"/api/jobs/{jid}/review", json={"decision": "approved", "comment": "ok"}).status_code == 200
    assert client.get("/api/jobs", params={"status": "needs_review", "unreviewed": True}).json() == []
    assert client.post(f"/api/jobs/{jid}/review", json={"decision": "maybe"}).status_code == 422
