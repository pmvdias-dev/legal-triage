import pytest
from pydantic import ValidationError
from app.schemas import Extraction


def test_valid_extraction():
    e = Extraction(doc_type="nda", summary="x", confidence=0.8)
    assert e.entities.parties == [] and e.is_legal_document


def test_bad_doc_type_rejected():
    with pytest.raises(ValidationError):
        Extraction(doc_type="poem", summary="x", confidence=0.8)


def test_confidence_range():
    with pytest.raises(ValidationError):
        Extraction(doc_type="nda", summary="x", confidence=1.5)
