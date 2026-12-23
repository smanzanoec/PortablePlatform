import logging

from .commanddevice import CommandDevice

module_logger = logging.getLogger(__name__)

# bonjour info
BONJOUR_ID = "MPM281PT"
CLASS_NAME = "CommandMPM281PT"

# incoming
CMD_ANSWER_PRESSURE = "P"
CMD_ANSWER_TEMPERATURE = "T"

# outgoing
CMD_REQUEST_PRESSURE = "RP"
CMD_REQUEST_TEMPERATURE = "RT"


class CommandMPM281PT(CommandDevice):
    def __init__(self):
        CommandDevice.__init__(self)
        self.register_all_requests()

    def register_all_requests(self):
        self.register_request(
            CMD_REQUEST_PRESSURE,
            CMD_ANSWER_PRESSURE,
            "pressure",
            self.handle_pressure_command,
        )

        self.register_request(
            CMD_REQUEST_TEMPERATURE,
            CMD_ANSWER_TEMPERATURE,
            "temperature",
            self.handle_temperature_command,
        )

    def handle_pressure_command(self, *arg):
        if arg[0]:
            self.pressure = float(arg[0])
            self.pressure_lock.ensure_released()

    def handle_temperature_command(self, *arg):
        if arg[0]:
            self.temperature = float(arg[0])
            self.temperature_lock.ensure_released()
