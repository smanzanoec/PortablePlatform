from .commanddevice import CommandDevice

import logging
module_logger = logging.getLogger(__name__)

# bonjour info
BONJOUR_ID = 'MCP9600'
CLASS_NAME = 'CommandMCP9600'

# incoming
CMD_ANSWER_THERMOCOUPLE = 'T'
CMD_ANSWER_AMBIENT = 'A'
CMD_ANSWER_ADC = 'ADC'

# outgoing
CMD_REQUEST_THERMOCOUPLE = 'RT'
CMD_REQUEST_AMBIENT = 'RA'
CMD_REQUEST_ADC = 'RADC'


class CommandMCP9600(CommandDevice):

    def __init__(self):
        CommandDevice.__init__(self)
        self.register_all_requests()

    def register_all_requests(self):
        self.register_request(
            CMD_REQUEST_THERMOCOUPLE,
            CMD_ANSWER_THERMOCOUPLE,
            'thermocouple',
            self.handle_thermocouple_command)

        self.register_request(
            CMD_REQUEST_AMBIENT,
            CMD_ANSWER_AMBIENT,
            'ambient',
            self.handle_ambient_command)

        self.register_request(
            CMD_REQUEST_ADC,
            CMD_ANSWER_ADC,
            'adc',
            self.handle_adc_command)

    def handle_thermocouple_command(self, *arg):
        if arg[0]:
            self.thermocouple = float(arg[0])
            self.thermocouple_lock.ensure_released()
    
    def handle_ambient_command(self, *arg):
        if arg[0]:
            self.ambient = float(arg[0])
            self.ambient_lock.ensure_released()
    
    def handle_adc_command(self, *arg):
        if arg[0]:
            self.adc = float(arg[0])
            self.adc_lock.ensure_released()
            