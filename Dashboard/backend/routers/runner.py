from fastapi import APIRouter, HTTPException, WebSocket

from ..log_stream import stream_to_websocket
from ..models import RunRequest
from ..paths import resolve_allowed
from ..runner_service import runner_service
from ..xdl_controller_service import xdl_service

router = APIRouter(tags=["runner"])


@router.post("/run")
def run_experiment(req: RunRequest):
    xdl_path = resolve_allowed(req.xdl_path, suffixes={".xdl"})
    json_path = resolve_allowed(req.json_path, suffixes={".json"})
    try:
        exp_id = runner_service.start_experiment(xdl_path, json_path, req.experiment_name, req.simulation)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "started", "name": runner_service.current_experiment_name, "experiment_id": exp_id}


@router.post("/stop")
def stop_experiment():
    if runner_service.stop_experiment():
        return {"status": "stopping"}
    return {"status": "not running"}


@router.post("/input")
def send_input(text: str):
    return {"status": "sent" if runner_service.send_input(text) else "failed"}


@router.get("/status")
def get_status():
    return {
        "running": runner_service.is_running,
        "current_experiment": runner_service.current_experiment_name,
        "xdl_active": xdl_service.is_active,
    }


@router.post("/logs/clear")
def clear_logs():
    runner_service.clear_logs()
    return {"status": "cleared"}


@router.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    # Replays the current run's output, then follows it until the run ends.
    chunks = runner_service.logs.follow(replay=True, until=lambda: not runner_service.is_running)
    await stream_to_websocket(websocket, chunks)
