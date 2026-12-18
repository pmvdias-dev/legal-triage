import json
import pathlib
import threading

import faiss
import numpy as np

from . import aws
from .config import settings

_lock = threading.Lock()
INDEX = None
DOCS: list[dict] = []


def embed(texts: list[str]) -> np.ndarray:
    """Titan Text Embeddings v2, one call per text. The dimension is read from the response, not hard-coded."""
    out = []
    for t in texts:
        body = json.dumps({"inputText": t[:8000], "dimensions": 1024, "normalize": True})
        r = aws.retry(lambda: aws.bedrock().invoke_model(
            modelId=settings.EMBED_MODEL_ID, body=body,
            contentType="application/json", accept="application/json"))
        out.append(json.loads(r["body"].read())["embedding"])
    v = np.ascontiguousarray(np.array(out, dtype="float32"))
    faiss.normalize_L2(v)
    return v


def build_index(kb_dir: str | None = None):
    kb_path = pathlib.Path(kb_dir or settings.KB_DIR)
    docs = [{"doc_id": p.stem, "path": str(p), "text": p.read_text(encoding="utf-8")}
            for p in sorted(kb_path.glob("*.md"))]                     # sorted = deterministic row order
    if not docs:
        raise RuntimeError(f"No .md files in {kb_path}")
    vecs = embed([d["text"] for d in docs])
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    return index, docs


def ensure_index() -> None:
    global INDEX, DOCS
    with _lock:
        if INDEX is None:
            INDEX, DOCS = build_index()


def is_ready() -> bool:
    return INDEX is not None


def search(query: str, k: int | None = None) -> list[dict]:
    ensure_index()
    k = min(k or settings.TOP_K, INDEX.ntotal)
    scores, ids = INDEX.search(embed([query]), k)
    return [{"doc_id": DOCS[i]["doc_id"], "text": DOCS[i]["text"], "score": round(float(s), 3)}
            for s, i in zip(scores[0], ids[0]) if i >= 0]
