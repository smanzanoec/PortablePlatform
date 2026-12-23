"""Commands the API is allowed to call on each device type.

These mirror the buttons in the Operations pages. The API calls methods by
name on hardware driver objects, so anything not listed here is refused;
add a command here when you add it to the UI.
"""

SERIAL_COMMANDS = {
    "PolarBearPlus": {
        "connect",
        "disconnect",
        "initialize_device",
        "set_temperature",
        "get_temperature",
        "set_speed",
        "start_stirring",
        "stop_stirring",
        "start_temperature_regulation",
        "stop_temperature_regulation",
    },
    "C3000SyringePump": {
        "connect",
        "disconnect",
        "initialize_device",
        "get_plunger_position",
        "move_plunger_absolute",
        "set_valve_position",
        "withdraw",
        "dispense",
    },
}

CHEMPUTER_COMMANDS = {
    "BaristaBotPneumaticController": {"switch_stirrer", "switch_empty", "switch_nitrogen", "switch_vacuum"},
    "BME280Sensor": {"get_pressure"},
    "SA89BSDSensor": {"get_pressure"},
    "MCP9600Thermocouple": {"get_thermocouple"},
}

XDL_COMMANDS = {"add", "transfer", "separate", "stir", "heat", "clean"}


def check_command(allowed: set, command: str, what: str) -> None:
    if command not in allowed:
        raise ValueError(f"Command '{command}' is not allowed for {what}")
