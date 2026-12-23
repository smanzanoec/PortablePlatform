import logging
from typing import Any, Dict

from .device_commands import SERIAL_COMMANDS, check_command
from .log_stream import LogStream

logger = logging.getLogger("serial_labware_service")
logger.setLevel(logging.INFO)


class SerialLabwareService:
    def __init__(self):
        self.devices: Dict[str, Any] = {}
        self.device_types: Dict[str, str] = {}
        self.device_status: Dict[str, Dict[str, Any]] = {}
        self.logs = LogStream()

        handler = self.logs.handler()
        logger.addHandler(handler)
        for name in ("SerialLabware", "seriallabware"):
            lib_logger = logging.getLogger(name)
            lib_logger.addHandler(handler)
            lib_logger.setLevel(logging.INFO)

    def create_device(self, device_type: str, name: str, args: Dict[str, Any]) -> bool:
        if name in self.devices:
            raise ValueError(f"Device {name} already exists")
        if device_type not in SERIAL_COMMANDS:
            raise ValueError(f"Unknown device type: {device_type}")
        try:
            import SerialLabware as sl
        except ImportError as e:
            raise RuntimeError("The SerialLabware package is not installed in the backend environment") from e

        is_chiller = device_type == "PolarBearPlus"
        connection_mode = args.get("connection_mode", "modbustcp" if is_chiller else "tcpip")
        address = args.get("address", "127.0.0.1")
        port = int(args.get("port", 502 if is_chiller else 5000))

        if is_chiller:
            device = sl.PolarBearPlus(name, connection_mode, address, port)
        else:
            switch_address = int(args.get("switch_address", 1))
            syringe_size = float(args.get("syringe_size", 12.5))
            device = sl.C3000SyringePump(name, connection_mode, address, port, switch_address, syringe_size)

        self.devices[name] = device
        self.device_types[name] = device_type
        self.device_status[name] = {"connected": False}
        logger.info(f"Created device {name} ({device_type}) at {address}:{port}")
        return True

    def execute_command(self, device_name: str, command: str, args: Dict[str, Any]):
        device = self.devices.get(device_name)
        if not device:
            raise ValueError("Device not found")
        check_command(SERIAL_COMMANDS[self.device_types[device_name]], command, device_name)
        method = getattr(device, command, None)
        if not callable(method):
            raise ValueError(f"Method {command} not found on device")

        logger.info(f"Executing {device_name}.{command}({args or {}})")
        result = method(**(args or {}))
        if command == "connect":
            self.device_status[device_name]["connected"] = True
        elif command == "disconnect":
            self.device_status[device_name]["connected"] = False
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
        self.device_status.pop(device_name, None)
        logger.info(f"Removed device {device_name}")
        return True

    def get_devices(self):
        return [
            {
                "name": name,
                "type": self.device_types[name],
                "connected": bool(self.device_status.get(name, {}).get("connected", False)),
            }
            for name in self.devices
        ]


serial_service = SerialLabwareService()
