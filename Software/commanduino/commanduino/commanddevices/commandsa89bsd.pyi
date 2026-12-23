from ..lock import Lock
from . import CommandDevice

class CommandSA89BSD(CommandDevice):
    pressure_lock: Lock
    temperature_lock: Lock
    def get_pressure(self) -> float: ...
    def get_temperature(self) -> float: ...
