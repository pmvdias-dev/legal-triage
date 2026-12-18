import io
import pytest
from PIL import Image
from app import vision


def test_prepare_image_resizes_and_reencodes():
    buf = io.BytesIO()
    Image.new("RGB", (4000, 3000), "white").save(buf, "PNG")
    out = Image.open(io.BytesIO(vision.prepare_image(buf.getvalue())))
    assert max(out.size) <= 1568 and out.format == "JPEG"


def test_prepare_image_rejects_garbage():
    with pytest.raises(Exception):
        vision.prepare_image(b"not an image")
