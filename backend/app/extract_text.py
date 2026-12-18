import io

import pymupdf
from docx import Document


def extract_text(raw: bytes, ext: str) -> str:
    if ext == ".pdf":
        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            return "\n".join(page.get_text() for page in pdf)
    if ext == ".docx":
        return "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
    if ext == ".txt":
        return raw.decode("utf-8", errors="replace")
    raise ValueError(f"unsupported extension {ext}")
