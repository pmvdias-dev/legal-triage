import pathlib
import re

DOC_EXT = {".pdf", ".docx", ".txt"}
IMG_EXT = {".png", ".jpg", ".jpeg"}
MAGIC = {".pdf": b"%PDF", ".docx": b"PK", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
MIN_TEXT_CHARS = 200


class InputError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def safe_name(filename: str) -> str:
    """Strip any path and odd characters. Stored keys use a server-made job_id; this is only for display."""
    base = pathlib.PurePath(filename or "upload").name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)[:100] or "upload"


def validate_upload(filename: str, raw: bytes, kind: str, max_bytes: int) -> str:
    """kind = 'document' | 'image'. Returns the lower-case extension. Raises InputError(status, msg)."""
    ext = pathlib.PurePath(filename or "").suffix.lower()
    allowed = DOC_EXT if kind == "document" else IMG_EXT
    if ext not in allowed:
        raise InputError(415, f"Unsupported {kind} type '{ext}'. Allowed: {sorted(allowed)}")
    if len(raw) > max_bytes:
        raise InputError(413, f"File too large (limit {max_bytes // (1024 * 1024)} MB)")
    if not raw:
        raise InputError(422, "File is empty")
    if ext in MAGIC and not raw.startswith(MAGIC[ext]):
        raise InputError(415, f"File content does not match extension '{ext}'")
    if ext == ".txt" and b"\x00" in raw[:4096]:
        raise InputError(415, "Binary data in a .txt file")
    return ext


def validate_text(text: str) -> str:
    text = (text or "").strip()
    if len(text) < MIN_TEXT_CHARS:
        raise InputError(422, f"Document has too little readable text (<{MIN_TEXT_CHARS} chars). "
                              "Scanned PDFs without a text layer are not supported.")
    return text


_PUNCT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                        "\u2013": "-", "\u2014": "-", "\u00a0": " "})


def norm(s: str) -> str:
    """Whitespace, case and curly-vs-straight punctuation are ignored when matching quotes."""
    return re.sub(r"\s+", " ", (s or "").translate(_PUNCT)).strip().lower()


def quote_in_text(quote: str, text: str) -> bool:
    """Cheap hallucination check: the quoted words must really occur in the uploaded document."""
    return bool(quote) and norm(quote) in norm(text)
