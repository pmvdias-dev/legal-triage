import json
import pathlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import aws
from .config import settings

COLUMNS = {"filename", "status", "outcome", "recommendation", "confidence", "review_reasons", "report",
           "usage", "review_decision", "review_comment", "error"}
JSON_COLUMNS = {"review_reasons", "report", "usage"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def db():
    pathlib.Path(settings.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS jobs(
            id TEXT PRIMARY KEY, filename TEXT, status TEXT, outcome TEXT, recommendation TEXT, confidence REAL,
            review_reasons TEXT, report TEXT, usage TEXT, review_decision TEXT, review_comment TEXT,
            error TEXT, created_at TEXT)""")


def create_job(job_id: str, filename: str) -> None:
    with db() as c:
        c.execute("INSERT INTO jobs(id, filename, status, created_at) VALUES (?,?,?,?)",
                  (job_id, filename, "queued", now()))


def update_job(job_id: str, **fields) -> None:
    bad = set(fields) - COLUMNS
    if bad:
        raise ValueError(f"unknown columns {bad}")                       # keys are whitelisted: no SQL injection via names
    vals = [json.dumps(v) if k in JSON_COLUMNS else v for k, v in fields.items()]
    with db() as c:
        c.execute(f"UPDATE jobs SET {', '.join(k + '=?' for k in fields)} WHERE id=?", [*vals, job_id])


def _row(r) -> dict:
    d = dict(r)
    for k in JSON_COLUMNS:
        d[k] = json.loads(d[k]) if d.get(k) else None
    return d


def get_job(job_id: str) -> dict | None:
    with db() as c:
        r = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return _row(r) if r else None


def list_jobs(statuses: list[str] | None = None, unreviewed_only: bool = False) -> list[dict]:
    q, args = "SELECT * FROM jobs", []
    where = []
    if statuses:
        where.append(f"status IN ({','.join('?' * len(statuses))})")
        args += statuses
    if unreviewed_only:
        where.append("review_decision IS NULL")
    if where:
        q += " WHERE " + " AND ".join(where)
    with db() as c:
        rows = c.execute(q + " ORDER BY created_at DESC LIMIT 200", args).fetchall()
    out = []
    for r in rows:
        d = _row(r)
        d.pop("report", None)                                            # list view stays small
        out.append(d)
    return out


def set_review(job_id: str, decision: str, comment: str) -> None:
    update_job(job_id, review_decision=decision, review_comment=comment)


# ---- S3 (disabled when S3_BUCKET is empty, e.g. local development) ----
def put_upload(job_id: str, safe_filename: str, raw: bytes) -> None:
    if settings.S3_BUCKET:
        aws.s3().put_object(Bucket=settings.S3_BUCKET, Key=f"uploads/{job_id}/{safe_filename}", Body=raw,
                            ServerSideEncryption="AES256")


def put_result(job_id: str, report: dict) -> None:
    if settings.S3_BUCKET:
        aws.s3().put_object(Bucket=settings.S3_BUCKET, Key=f"results/{job_id}.json",
                            Body=json.dumps(report).encode(), ContentType="application/json",
                            ServerSideEncryption="AES256")


def sync_kb() -> int:
    """Download kb/*.md from S3 into KB_DIR so the bucket is the system of record. Returns number of files."""
    if not settings.S3_BUCKET:
        return 0
    dest = pathlib.Path(settings.KB_DIR)
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for page in aws.s3().get_paginator("list_objects_v2").paginate(Bucket=settings.S3_BUCKET, Prefix="kb/"):
        for obj in page.get("Contents", []):
            name = pathlib.PurePath(obj["Key"]).name
            if name.endswith((".md", ".json")):
                aws.s3().download_file(settings.S3_BUCKET, obj["Key"], str(dest / name))
                n += 1
    return n
