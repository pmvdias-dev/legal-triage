from . import rules, vision
from .schemas import Extraction


def _spec(name: str, description: str) -> dict:
    return {"toolSpec": {"name": name, "description": description,
                         "inputSchema": {"json": {"type": "object", "properties": {}}}}}


def make_toolbox(extraction: dict, image: bytes | None, image_ext: str | None):
    """Returns (toolConfig for Converse, dispatch whitelist, box). `box` collects results for the graph."""
    box: dict = {}
    ext = Extraction(**extraction)

    def get_routing_metadata():
        box["routing"] = rules.route(ext, box.get("image_findings"))
        return box["routing"]

    def list_missing_fields():
        box["missing_fields"] = rules.missing_fields(ext)
        return {"missing": box["missing_fields"]}

    dispatch = {"get_routing_metadata": get_routing_metadata, "list_missing_fields": list_missing_fields}
    specs = [
        _spec("get_routing_metadata",
              "Get department, sensitivity and routing tag for the document under review, from company rules. "
              "Call after the image (if any) has been analysed."),
        _spec("list_missing_fields",
              "List mandatory facts (parties, dates, governing law) that the extraction did not find."),
    ]
    if image is not None:
        def analyze_signature_image():
            box["image_findings"] = vision.analyze_image(image, image_ext or ".jpg").model_dump()
            return box["image_findings"]
        dispatch["analyze_signature_image"] = analyze_signature_image
        specs.insert(0, _spec("analyze_signature_image",
                              "Inspect the attached signature-page image: is it signed, dated, legible? "
                              "Use this whenever an image is attached."))
    return {"tools": specs}, dispatch, box
