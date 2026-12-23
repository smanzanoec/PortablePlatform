"""Runtime configuration, read from environment variables.

Every setting has a default that works for local development from a clone of
this repository. See README.md ("Configuration") for the full list.
"""

import logging
import os
import sys
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent


def _path_from_env(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser().resolve() if value else default


def _scan_dir_from_env() -> Optional[Path]:
    value = os.getenv("BBOT_DATA_DIR")
    if not value:
        return None
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        logger.warning("BBOT_DATA_DIR=%s does not exist; only generated recipes will be available.", path)
        return None
    return path


# Folder scanned for recipes (.xdl + .json pairs) and past experiment logs.
SCAN_DIR: Optional[Path] = _scan_dir_from_env()

# Folder that recipes created in the dashboard are written to.
GENERATED_DIR: Path = _path_from_env("BBOT_GENERATED_DIR", PROJECT_ROOT / "generated_recipes")

# SQLite database file.
DB_PATH: Path = _path_from_env("BBOT_DB_PATH", BACKEND_DIR / "experiments.db")

# Output folder for interactive XDL controller sessions.
XDL_OUTPUT_DIR: Path = _path_from_env("BBOT_XDL_OUTPUT_DIR", PROJECT_ROOT / "logs")

# Python interpreter used to run experiments. It must have the Chemputer
# packages installed (ChemputerAPI, SerialLabware, chempiler, xdl, baristabotxdl).
RUNNER_PYTHON: str = os.getenv("BBOT_PYTHON") or sys.executable
RUNNER_SCRIPT: Path = PROJECT_ROOT / "universal_runner.py"

# Browser origins allowed to call the API (comma separated).
CORS_ORIGINS: List[str] = [
    o.strip()
    for o in os.getenv("BBOT_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]


def data_roots() -> List[Path]:
    """Folders the API may read from and write to. Everything else is off limits."""
    return [root for root in (SCAN_DIR, GENERATED_DIR) if root is not None]
