import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# No-op when .env is absent (Docker/EC2). Real environment variables win over the file.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _frontend_default() -> str:
    return str(Path(__file__).resolve().parents[2] / "frontend" / "dist")   # output of `npm run build`


@dataclass
class Settings:
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    BEDROCK_MODEL_ID: str = os.getenv("BEDROCK_MODEL_ID", "")
    EMBED_MODEL_ID: str = os.getenv("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
    S3_BUCKET: str = os.getenv("S3_BUCKET", "")
    DB_PATH: str = os.getenv("DB_PATH", "./data/triage.db")
    KB_DIR: str = os.getenv("KB_DIR", "../kb")
    FRONTEND_DIR: str = os.getenv("FRONTEND_DIR", _frontend_default())
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_RETRIEVAL_TRIES: int = int(os.getenv("MAX_RETRIEVAL_TRIES", "2"))
    MAX_ANSWER_TRIES: int = int(os.getenv("MAX_ANSWER_TRIES", "2"))
    MAX_TOOL_STEPS: int = int(os.getenv("MAX_TOOL_STEPS", "6"))
    TOP_K: int = int(os.getenv("TOP_K", "4"))
    CONFIDENCE_REVIEW_THRESHOLD: float = float(os.getenv("CONFIDENCE_REVIEW_THRESHOLD", "0.7"))


settings = Settings()
