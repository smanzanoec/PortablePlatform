import logging
from pathlib import Path
from typing import Any, Dict, Optional

from . import config
from .device_commands import XDL_COMMANDS, check_command
from .graph_utils import graph_uses_simulation
from .log_stream import LogStream

logger = logging.getLogger("xdl_controller")
logger.setLevel(logging.INFO)


class XDLControllerService:
    def __init__(self):
        self.is_active = False
        self.experiment_name: Optional[str] = None
        self.logs = LogStream()
        self.c = None
        self.xdlc = None
        self._handler = self.logs.handler()
        logger.addHandler(self._handler)

    def initialize(self, graph_file: Path, experiment_name: str, simulation: Optional[bool] = None) -> bool:
        if self.is_active:
            raise RuntimeError("Controller already active")

        config.XDL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        if simulation is None:
            simulation = graph_uses_simulation(graph_file)

        logger.info(f"Initializing XDL Controller for {experiment_name} (simulation={simulation})")
        logger.info(f"Loading Graph: {graph_file}")

        try:
            import ChemputerAPI
            import SerialLabware
            from baristabotxdl import BaristabotPlatform
            from chempiler import Chempiler
            from xdl import XDLController
        except ImportError as e:
            logger.error(f"Failed to import platform/controller modules: {e}")
            raise RuntimeError(f"Chemputer packages are not installed in the backend environment: {e}") from e

        try:
            self.c = Chempiler(
                experiment_code=experiment_name,
                graph_file=str(graph_file),
                output_dir=str(config.XDL_OUTPUT_DIR),
                simulation=bool(simulation),
                device_modules=[ChemputerAPI, SerialLabware],
            )
            self.c.logger.addHandler(self._handler)
            self.xdlc = XDLController(BaristabotPlatform, self.c, str(graph_file))
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            self.c = None
            self.xdlc = None
            raise

        self.experiment_name = experiment_name
        self.is_active = True
        logger.info("Platform initialized. Ready for commands.")
        return True

    def execute_command(self, command: str, args: Dict[str, Any]) -> bool:
        if not self.is_active or self.xdlc is None:
            raise RuntimeError("Controller not initialized")
        check_command(XDL_COMMANDS, command, "the XDL controller")

        logger.info(f"Executing: {command}({args})")
        method = getattr(self.xdlc, command, None)
        if not callable(method):
            raise ValueError(f"Unknown command '{command}'")
        try:
            method(**(args or {}))
        except Exception as e:
            logger.error(f"Error executing command '{command}': {e}")
            raise
        logger.info(f"Command '{command}' completed successfully.")
        return True

    def shutdown(self) -> bool:
        if not self.is_active:
            return False
        logger.info("Shutting down XDL Controller...")
        if self.c:
            for step in ("stop_sensor_thread", "disconnect"):
                try:
                    getattr(self.c, step)()
                except Exception as e:
                    logger.warning(f"{step} failed during shutdown: {e}")
        self.is_active = False
        self.experiment_name = None
        self.c = None
        self.xdlc = None
        logger.info("Shutdown complete.")
        return True


xdl_service = XDLControllerService()
