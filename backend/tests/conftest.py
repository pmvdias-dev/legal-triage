import os, pathlib, tempfile

_tmp = tempfile.mkdtemp()
os.environ["DB_PATH"] = os.path.join(_tmp, "test.db")          # set BEFORE importing app modules
os.environ["KB_DIR"] = str(pathlib.Path(__file__).resolve().parents[2] / "kb")
os.environ.setdefault("BEDROCK_MODEL_ID", "test-model")
os.environ.setdefault("S3_BUCKET", "")                          # empty = S3 disabled

import pytest

def pytest_collection_modifyitems(config, items):
    if os.getenv("RUN_AWS") == "1":
        return
    skip = pytest.mark.skip(reason="set RUN_AWS=1 to run AWS tests")
    for item in items:
        if "aws" in item.keywords:
            item.add_marker(skip)
