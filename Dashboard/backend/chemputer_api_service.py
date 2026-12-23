import logging
from typing import Any, Dict

from .device_commands import CHEMPUTER_COMMANDS, check_command
from .log_stream import LogStream

logger = logging.getLogger("chemputer_api_service")
logger.setLevel(logging.INFO)


class ChemputerAPIService:
    def __init__(self):
        self.devices: Dict[str, Any] = {}
        self.device_types: Dict[str, str] = {}
        self.connected: Dict[str, bool] = {}
        self.logs = LogStream()

        handler = self.logs.handler()
        logger.addHandler(handler)
        for name in ("ChemputerAPI", "chemputerapi", "chemputer_api"):
            lib_logger = logging.getLogger(name)
            lib_logger.addHandler(handler)
            lib_logger.setLevel(logging.INFO)

    def create_device(self, device_type: str, name: str, args: Dict[str, Any]) -> bool:
        if name in self.devices:
            raise ValueError(f"Device {name} already exists")
        if device_type not in CHEMPUTER_COMMANDS:
            raise ValueError(f"Unknown device type: {device_type}")
        try:
            import ChemputerAPI as chem
        except ImportError as e:
            raise RuntimeError("The ChemputerAPI package is not installed in the backend environment") from e

        connection_mode = args.get("connection_mode", "tcpip")
        address = args.get("address", "127.0.0.1")
        port = int(args.get("port", 5000))
        simulation = bool(args.get("simulation", True))
        channel = args.get("channel")
        channel = int(channel) if channel is not None else None

        cls = getattr(chem, device_type)
        if device_type == "BaristaBotPneumaticController":
            device = cls(name, connection_mode, address, port, simulation)
        else:
            device = cls(name, connection_mode, address, port, simulation, channel)

        connected = True
        if not simulation and hasattr(device, "initialize_device"):
            try:
                device.initialize_device()
            except Exception as e:
                connected = False
                logger.error(f"Failed to initialise {name}: {e}")

        self.devices[name] = device
        self.device_types[name] = device_type
        self.connected[name] = connected
        logger.info(
            f"Created Chemputer device {name} ({device_type}) at {address}:{port}, simulation={simulation}"
        )
        return True

    def execute_command(self, device_name: str, command: str, args: Dict[str, Any]):
        device = self.devices.get(device_name)
        if not device:
            raise ValueError("Device not found")
        check_command(CHEMPUTER_COMMANDS[self.device_types[device_name]], command, device_name)
        method = getattr(device, command, None)
        if not callable(method):
            raise ValueError(f"Method {command} not found on device")

        logger.info(f"Executing {device_name}.{command}({args or {}})")
        result = method(**(args or {}))
        logger.info(f"Result {device_name}.{command} -> {result}")
        return result

    def remove_device(self, device_name: str) -> bool:
        device = self.devices.pop(device_name, None)
        if device is None:
            return False
        try:
            if hasattr(device, "disconnect"):
                device.disconnect()
        except Exception as e:
            logger.warning(f"Error disconnecting {device_name}: {e}")
        self.device_types.pop(device_name, None)
        self.connected.pop(device_name, None)
        logger.info(f"Removed Chemputer device {device_name}")
        return True

    def get_devices(self):
        return [
            {
                "name": name,
                "type": self.device_types[name],
                "connected": self.connected.get(name, False),
                "simulation": getattr(dev, "simulation", None),
            }
            for name, dev in self.devices.items()
        ]


chem_service = ChemputerAPIService()
