from ..lock import Lock
from . import CommandDevice

class CommandSHT31(CommandDevice):
    humidity_lock: Lock
    celsius_lock: Lock
    def get_humidity(self) -> float: ...
    def get_celsius(self) -> float: ...
