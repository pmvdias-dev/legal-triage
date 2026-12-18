import pathlib
from app.extract_text import extract_text

DOCS = pathlib.Path(__file__).resolve().parents[2] / "eval" / "docs"


def test_txt():
    assert "x" in extract_text(b"hello x", ".txt")


def test_pdf_sample():
    raw = (DOCS / "01_mutual_nda.pdf").read_bytes()
    assert len(extract_text(raw, ".pdf")) > 200


def test_docx_sample():
    raw = (DOCS / "02_service_agreement_auto_renew_unlimited_liability.docx").read_bytes()
    assert len(extract_text(raw, ".docx")) > 200
