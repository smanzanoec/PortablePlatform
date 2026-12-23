from . import CommandDevice
from ..lock import Lock


class CommandMPM281PT(CommandDevice):
    pressure_lock: Lock
    temperature_lock: Lock
    def get_pressure(self) -> float: ...
    def get_temperature(self) -> float: ...

