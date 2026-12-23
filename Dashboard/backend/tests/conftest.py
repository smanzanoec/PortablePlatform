import os
import sys
import tempfile
from pathlib import Path

import pytest

# Configure the app for an isolated temp area *before* any backend import.
_TMP = Path(tempfile.mkdtemp(prefix="bbot-tests-")).resolve()
DATA_DIR = _TMP / "data"
GENERATED_DIR = _TMP / "generated"
OUTSIDE_DIR = _TMP / "outside"
for d in (DATA_DIR, GENERATED_DIR, OUTSIDE_DIR):
    d.mkdir()

os.environ["BBOT_DATA_DIR"] = str(DATA_DIR)
os.environ["BBOT_GENERATED_DIR"] = str(GENERATED_DIR)
os.environ["BBOT_DB_PATH"] = str(_TMP / "test.db")
os.environ["BBOT_XDL_OUTPUT_DIR"] = str(_TMP / "xdl-logs")
os.environ["BBOT_PYTHON"] = sys.executable

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import SQLModel  # noqa: E402

from backend.database import create_db_and_tables, engine  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    SQLModel.metadata.drop_all(engine)
    create_db_and_tables()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def data_dir():
    return DATA_DIR


@pytest.fixture
def generated_dir():
    return GENERATED_DIR


@pytest.fixture
def outside_dir():
    return OUTSIDE_DIR
