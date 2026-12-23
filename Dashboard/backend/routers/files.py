import json
import logging

import pandas as pd
from fastapi import APIRouter, HTTPException

from ..graph_utils import extract_devices
from ..models import GraphExtractRequest, SaveFileRequest, SaveGraphRequest
from ..paths import resolve_allowed
from ..scanner_service import scan_recipes

logger = logging.getLogger(__name__)
router = APIRouter(tags=["files"])

# Only recipe files can be written through the API.
EDITABLE_SUFFIXES = {".xdl", ".json"}


def csv_records(path) -> list:
    """Read a CSV as JSON-safe records (blank cells become null, not NaN)."""
    df = pd.read_csv(path)
    return df.astype(object).where(pd.notna(df), None).to_dict(orient="records")


@router.get("/file_content")
def get_file_content(path: str):
    abs_path = resolve_allowed(path)
    if not abs_path.is_file():
        raise HTTPException(status_code=400, detail="Not a file")
    try:
        if abs_path.suffix == ".csv":
            return csv_records(abs_path)
        if abs_path.suffix == ".json":
            return json.loads(abs_path.read_text())
        return {"content": abs_path.read_text(errors="replace")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read {abs_path.name}: {e}")


@router.post("/graph/save")
def save_graph(req: SaveGraphRequest):
    abs_path = resolve_allowed(req.file_path, suffixes={".json"})
    try:
        abs_path.write_text(json.dumps(req.content, indent=2))
    except OSError as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"status": "success", "message": "Graph saved successfully"}


@router.post("/file/save")
def save_file(req: SaveFileRequest):
    abs_path = resolve_allowed(req.file_path, suffixes=EDITABLE_SUFFIXES)
    try:
        abs_path.write_text(req.content)
    except OSError as e:
        raise HTTPException(status_code=500, detail=str(e))
    scan_recipes()
    return {"status": "success", "message": "File saved successfully"}


@router.post("/graph/extract_devices")
def extract_devices_from_graph(req: GraphExtractRequest):
    abs_path = resolve_allowed(req.file_path, suffixes={".json"})
    try:
        data = json.loads(abs_path.read_text())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid graph JSON: {e}")
    return {"devices": extract_devices(data)}
