import re
import zlib

import faiss
import numpy as np
import pytest

from app import kb


def fake_embed(texts):
    v = np.zeros((len(texts), 512), dtype="float32")
    for i, t in enumerate(texts):
        for w in re.findall(r"[a-z]+", t.lower()):
            v[i, zlib.crc32(w.encode()) % 512] += 1
    faiss.normalize_L2(v)
    return v


@pytest.fixture
def small_kb(tmp_path, monkeypatch):
    (tmp_path / "auto-renewal.md").write_text("automatic renewal reminder notice period renew term")
    (tmp_path / "liability.md").write_text("liability cap unlimited fees indirect losses")
    (tmp_path / "payment.md").write_text("payment invoice days interest late price")
    monkeypatch.setattr(kb, "embed", fake_embed)
    monkeypatch.setattr(kb, "INDEX", None)
    idx, docs = kb.build_index(str(tmp_path))
    monkeypatch.setattr(kb, "INDEX", idx)
    monkeypatch.setattr(kb, "DOCS", docs)
    return docs


def test_row_order_is_sorted(small_kb):
    assert [d["doc_id"] for d in small_kb] == ["auto-renewal", "liability", "payment"]


def test_search_returns_expected_doc_first(small_kb):
    assert kb.search("automatic renewal reminder")[0]["doc_id"] == "auto-renewal"
    assert kb.search("late payment interest")[0]["doc_id"] == "payment"


def test_search_always_returns_k_without_threshold(small_kb):
    assert len(kb.search("completely unrelated astronomy words", k=3)) == 3


@pytest.mark.aws
def test_live_retrieval_expected_docs():
    """Retrieval baseline against the REAL KB + Titan. Run: $env:RUN_AWS=1; pytest -m aws -s"""
    from app.config import settings
    kb.INDEX = None
    kb.ensure_index()
    cases = {
        "supplier has no cap on damages": "liability-caps",
        "contract renews itself each year": "auto-renewal",
        "how long must secrets be kept private": "nda-standard-terms",
        "which courts decide disputes": "governing-law",
    }
    for q, expected in cases.items():
        res = kb.search(q)
        print(q, "->", [(r["doc_id"], r["score"]) for r in res])
        assert expected in [r["doc_id"] for r in res], q
