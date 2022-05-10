import logging
import threading
import time

from SerialLabware import C3000
from .device import ChemputerDevice


class SimChemputerTricontC3000(ChemputerDevice):
    def __init__(self, port=None, address=None, mode='ethernet', switch=None, clockwise=True, name="", num_positions=6, has_pump=True, **kwargs):
        self.port = port
        self.address = address
        self.clockwise = clockwise
        self.name = name
        self.num_positions = num_positions
        self.has_pump = has_pump
        self.mode = mode
        self.switch = switch

        self.logger = logging.getLogger("main_logger.sim_logger")

    @property
    def capabilities(self):
        #num_positions = self.num_positions + 1 #SMZ
        route_ops = [
            ('route', -1, 1),
            ('route', -1, 2),
            ('route', -1, 3),
            ('route', -1, 4),
            ('route', -1, 5),
            ('route', -1, 6),
            ('route', 1, -1),
            ('route', 2, -1),
            ('route', 3, -1),
            ('route', 4, -1),
            ('route', 5, -1),
            ('route', 6, -1)
        ]
        pump_ops = ["pump", ("sink", 0), ("source", 0)]

        return route_ops + pump_ops

    def execute(self, cmd, volume, speed, **kwargs):
        super().execute(cmd, volume=volume, speed=speed, **kwargs)  # SMZ added volume


class ChemputerTricontC3000(SimChemputerTricontC3000):

    # class variable holding the shared connections to the various
    # serial ports
    CONNECTIONS = {}

    def __init__(
        self,
        port=None,
        address=None,
        mode='ethernet',
        switch=None,
        clockwise=True,
        name="",
        num_positions=6,
        has_pump=True,
        max_volume=int,
        **kwargs):
        super().__init__(port, address, name, num_positions, has_pump,max_volume,**kwargs)
        self.logger = logging.getLogger("main_logger.serial_device_logger")

        self.name = name
        self.switch = switch

        if port not in self.CONNECTIONS:
            self.logger.debug(
                f"Openning new connection on port {port}.")
            self.device = C3000(port=port, device_name=name, address=address,mode=mode)
            self.CONNECTIONS[port] = self.device

        else:
            self.logger.debug(f"Reusing connection on port {port}.")
            self.device = self.CONNECTIONS[port]
        

        self.device.init_pump_full(switch=switch,max_volume=max_volume)

    def wait_until_ready(self): ###SMZ to avoid starting other functions while pump is still adding reagents
        """
        Waits until the device is ready
        """
        while self.device.is_pump_busy(switch=self.switch):
            time.sleep(0.1)
        
    
    def execute(self, cmd, volume, speed, **kwargs):  # SMZ added volume and speed
        super().execute(cmd, volume=volume, speed=speed, **kwargs)  # SMZ added volume
        if cmd[0] == "source":
            self.device.dispense_relative(volume_in_ml=volume,speed=speed,switch=self.switch)  # SMZ connect to C3000
        elif cmd[0] == "sink":
            self.device.aspirate_relative(volume_in_ml=volume,speed=speed,switch=self.switch)  # SMZ connect to C3000
        elif cmd[0] == "route":
            _, port_in, port_out = cmd
            port = port_out if port_in == -1 else port_in
            self.device.set_valve_position(position=port,switch=self.switch)


