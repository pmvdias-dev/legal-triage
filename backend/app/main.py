import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import jobs, kb, storage, validation
from .config import settings
from .extract_text import extract_text
from .logutil import log
from .schemas import ReviewDecision


@asynccontextmanager
async def lifespan(app: FastAPI):
    storage.init_db()
    try:
        log("kb_sync", files=storage.sync_kb())
        kb.ensure_index()
        log("index_ready", docs=len(kb.DOCS))
    except Exception as e:                      # app still starts; /health shows index_ready=false and uploads return 503
        log("startup_index_failed", level="ERROR", error=repr(e)[:300])
    yield


app = FastAPI(title="Legal Contract Triage", lifespan=lifespan)


@app.exception_handler(validation.InputError)
async def input_error_handler(request, exc: validation.InputError):
    return JSONResponse(status_code=exc.status, content={"error": exc.message})


@app.exception_handler(Exception)
async def unhandled(request, exc: Exception):
    log("unhandled", level="ERROR", path=str(request.url.path), error=repr(exc)[:300])
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.get("/health")
def health():
    return {"status": "ok", "index_ready": kb.is_ready(), "model": settings.BEDROCK_MODEL_ID}


@app.post("/api/jobs")
def create_job(document: UploadFile = File(...), image: UploadFile | None = File(None)):
    if not kb.is_ready():
        return JSONResponse(status_code=503, content={"error": "Knowledge base is not ready yet. Try again shortly."})
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    raw = document.file.read(limit + 1)
    ext = validation.validate_upload(document.filename, raw, "document", limit)
    try:
        text = validation.validate_text(extract_text(raw, ext))
    except validation.InputError:
        raise
    except Exception:
        raise validation.InputError(422, "The document could not be read (corrupt or unsupported file).")
    img_raw, img_ext = None, None
    if image is not None and image.filename:
        img_raw = image.file.read(limit + 1)
        img_ext = validation.validate_upload(image.filename, img_raw, "image", limit)
    job_id = str(uuid.uuid4())
    name = validation.safe_name(document.filename)
    storage.create_job(job_id, name)
    storage.put_upload(job_id, name, raw)
    if img_raw:
        storage.put_upload(job_id, "image" + img_ext, img_raw)
    log("job_created", job_id=job_id, bytes=len(raw), has_image=bool(img_raw))
    jobs.start_job(job_id, name, text, img_raw, img_ext)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}/stream")
def stream(job_id: str):
    def gen():
        i = 0
        while True:
            evs = jobs.EVENTS.get(job_id)
            if evs is None:                                   # finished before a restart, or unknown id
                yield _sse("complete", {"job_id": job_id})
                return
            while i < len(evs):
                e = evs[i]
                i += 1
                yield _sse(e["event"], e["data"])
                if e["event"] in ("complete", "error"):
                    return
            time.sleep(0.3)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    j = storage.get_job(job_id)
    if not j:
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    return j


@app.get("/api/jobs")
def list_jobs(status: str | None = Query(None), unreviewed: bool = False):
    statuses = [s for s in (status or "").split(",") if s] or None
    return storage.list_jobs(statuses, unreviewed)


@app.post("/api/jobs/{job_id}/review")
def review(job_id: str, body: ReviewDecision):
    if not storage.get_job(job_id):
        return JSONResponse(status_code=404, content={"error": "Job not found"})
    storage.set_review(job_id, body.decision, body.comment)
    log("review", job_id=job_id, decision=body.decision)
    return {"ok": True}


# static frontend LAST, so /api and /health take precedence. Skipped until `npm run build` has produced dist/.
if os.path.isdir(settings.FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=settings.FRONTEND_DIR, html=True), name="frontend")
