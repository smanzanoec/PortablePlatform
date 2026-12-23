from . import CommandDevice
from ..lock import Lock


class CommandMCP9600(CommandDevice):
    thermocouple_lock: Lock
    ambient_lock: Lock
    adc_lock: Lock
    def get_thermocouple(self) -> float: ...
    def get_ambient(self) -> float: ...
    def get_adc(self) -> float: ...
