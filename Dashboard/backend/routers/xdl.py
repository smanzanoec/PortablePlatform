import logging

from fastapi import APIRouter, HTTPException, WebSocket

from ..log_stream import stream_to_websocket
from ..models import GraphExtractRequest, XDLExecuteRequest, XDLInitRequest
from ..paths import resolve_allowed
from ..xdl_controller_service import xdl_service
from ..xdl_parser import parse_xdl_steps

logger = logging.getLogger(__name__)
router = APIRouter(prefix="", tags=["xdl"])


@router.post("/xdl/init")
def xdl_init(req: XDLInitRequest):
    graph_file = resolve_allowed(req.graph_file, suffixes={".json"})
    try:
        xdl_service.initialize(graph_file, req.experiment_name, req.simulation)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "initialized"}


@router.post("/xdl/execute")
def xdl_execute(req: XDLExecuteRequest):
    try:
        xdl_service.execute_command(req.command, req.args)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "executed"}


@router.post("/xdl/shutdown")
def xdl_shutdown():
    return {"status": "stopped" if xdl_service.shutdown() else "not active"}


@router.get("/xdl/status")
def xdl_status():
    return {"active": xdl_service.is_active, "experiment_name": xdl_service.experiment_name}


@router.post("/xdl/parse")
def xdl_parse(req: GraphExtractRequest):
    abs_path = resolve_allowed(req.file_path, suffixes={".xdl"})
    try:
        steps = parse_xdl_steps(abs_path)
    except Exception as e:
        logger.warning("XDL parse error for %s: %s", abs_path, e)
        raise HTTPException(status_code=400, detail=f"Failed to parse XDL: {e}")
    return {"steps": steps}


@router.websocket("/ws/xdl/logs")
async def websocket_xdl_logs(websocket: WebSocket):
    await stream_to_websocket(websocket, xdl_service.logs.follow())
