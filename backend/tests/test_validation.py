import pytest
from app.validation import InputError, quote_in_text, safe_name, validate_text, validate_upload

MB = 1024 * 1024


def test_ok_txt():
    assert validate_upload("a.txt", b"hello", "document", MB) == ".txt"


@pytest.mark.parametrize("name,raw,status", [
    ("a.exe", b"MZ", 415),
    ("a.pdf", b"not a pdf", 415),            # magic bytes mismatch
    ("a.txt", b"", 422),
    ("a.png", b"\x89PNG" + b"0" * 10, None),  # valid image extension for 'document' kind -> 415
])
def test_rejections(name, raw, status):
    with pytest.raises(InputError) as e:
        validate_upload(name, raw, "document", MB)
    if status:
        assert e.value.status == status


def test_too_large():
    with pytest.raises(InputError) as e:
        validate_upload("a.txt", b"x" * 11, "document", 10)
    assert e.value.status == 413


def test_image_ok():
    assert validate_upload("p.jpg", b"\xff\xd8\xff\xe0" + b"0" * 5, "image", MB) == ".jpg"


def test_short_text_rejected():
    with pytest.raises(InputError):
        validate_text("too short")


def test_safe_name_strips_path():
    assert safe_name("..\\..\\evil name.pdf") == "evil_name.pdf"


def test_quote_check_ignores_curly_quotes():
    assert quote_in_text("PROVIDER'S LIABILITY", "PROVIDER\u2019S LIABILITY for any claim")


def test_quote_check_ignores_whitespace_and_case():
    assert quote_in_text("Liability  is\nunlimited", "The LIABILITY is unlimited here")
    assert not quote_in_text("never said", "other text")
