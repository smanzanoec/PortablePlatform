"""Endpoints for the two directly controlled device families.

Both expose the same shape:
  POST /{prefix}/device/create | execute | disconnect
  GET  /{prefix}/devices
  WS   /ws/{prefix}/logs
"""

from fastapi import APIRouter, HTTPException, WebSocket

from ..chemputer_api_service import chem_service
from ..log_stream import stream_to_websocket
from ..models import CreateDeviceRequest, DisconnectRequest, ExecuteCommandRequest
from ..serial_labware_service import serial_service


def make_device_router(prefix: str, service) -> APIRouter:
    router = APIRouter(tags=[prefix])

    @router.post(f"/{prefix}/device/create")
    def create_device(req: CreateDeviceRequest):
        try:
            service.create_device(req.device_type, req.name, req.args)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
        return {"status": "created"}

    @router.post(f"/{prefix}/device/execute")
    def execute(req: ExecuteCommandRequest):
        try:
            result = service.execute_command(req.device_name, req.command, req.args)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
        return {"status": "success", "result": result}

    @router.post(f"/{prefix}/device/disconnect")
    def disconnect(req: DisconnectRequest):
        try:
            removed = service.remove_device(req.device_name)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
        return {"status": "disconnected" if removed else "not found"}

    @router.get(f"/{prefix}/devices")
    def get_devices():
        return service.get_devices()

    @router.websocket(f"/ws/{prefix}/logs")
    async def logs(websocket: WebSocket):
        await stream_to_websocket(websocket, service.logs.follow())

    return router


serial_router = make_device_router("serial", serial_service)
chemputer_router = make_device_router("chemputer", chem_service)
