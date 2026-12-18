from app.tools import make_toolbox

EXT = {"doc_type": "nda", "summary": "x", "confidence": 0.9}


def test_no_image_tool_without_image():
    cfg, dispatch, _ = make_toolbox(EXT, None, None)
    assert "analyze_signature_image" not in dispatch
    assert {t["toolSpec"]["name"] for t in cfg["tools"]} == set(dispatch)


def test_image_tool_present_with_image(monkeypatch):
    from app import vision
    from app.schemas import ImageFindings
    monkeypatch.setattr(vision, "analyze_image", lambda raw, ext: ImageFindings(signed=False, legible=True, confidence=0.9))
    cfg, dispatch, box = make_toolbox(EXT, b"x", ".png")
    assert dispatch["analyze_signature_image"]()["signed"] is False
    assert dispatch["get_routing_metadata"]()["routing_tag"] == "needs-review"   # unsigned -> review


def test_missing_fields_tool():
    _, dispatch, box = make_toolbox(EXT, None, None)
    assert dispatch["list_missing_fields"]()["missing"] == ["parties", "dates", "governing_law"]
