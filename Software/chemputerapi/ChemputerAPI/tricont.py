"""
"API for Tricontinental pumps and valves
============================================================
.. module:: Chemputer_Device_API
   :platform: Unix, Windows
   :synopsis: Control Tricontinental pumps and valves.
"""

import logging
import time

from SerialLabware import C3000SyringePump

from .device import ChemputerDevice

# class variable holding the shared connections to the various ports
CONNECTIONS = {}


class AbstractTricontC3000(ChemputerDevice):
    @property
    def capabilities(self):
        route_ops = [
            ("route", -1, 1),
            ("route", -1, 2),
            ("route", -1, 3),
            ("route", -1, 4),
            ("route", -1, 5),
            ("route", -1, 6),
            ("route", 1, -1),
            ("route", 2, -1),
            ("route", 3, -1),
            ("route", 4, -1),
            ("route", 5, -1),
            ("route", 6, -1),
        ]

        pump_ops = ["pump", ("sink", 0), ("source", 0)]

        return route_ops + pump_ops


class SimChemputerTricontC3000(AbstractTricontC3000):
    def __init__(
        self,
        name: str = None,
        port: int = None,
        address: str = None,
        max_volume: int = None,
        connection_mode: str = None,
        switch_address: str = None,
        valve_type: str = "6PORT_DISTR",
        resolution: str = "N2",
        **kwargs,
    ):

        self.name = name
        self.logger = logging.getLogger("main_logger.sim_logger")

        self.device = C3000SyringePump(
            device_name=name,
            connection_mode=connection_mode,
            address=address,
            port=port,
            switch_address=switch_address,
            syringe_size=max_volume,
            resolution=resolution,
            valve_type=valve_type,
        )
        # Set device to simulation mode
        self.device.simulation = True

    def execute(self, cmd, volume, speed, **kwargs):
        # speed and volume are required since pump and valve are together
        super().execute(cmd, volume=volume, speed=speed, **kwargs)


class ChemputerTricontC3000(AbstractTricontC3000):
    """
    Gives the user control over the pump commands

    Args:
        name (str): Optional name of the device
        port (int): Connection port
        address (str): Address of the pump
        connection_mode (str): type of connection stablished
        switch_address (str): swicth address on the back of the pump
        valve_type (str): Valve type in the tricont
        reoslution (str): resolution mode to calculate number of steps/volume
    """

    def __init__(
        self,
        name: str = None,
        port: int = None,
        address: str = None,
        max_volume: int = None,
        connection_mode: str = None,
        switch_address: str = None,
        valve_type: str = "6PORT_DISTR",
        resolution: str = "N2",
        clockwise: bool = True,
        **kwargs,
    ):

        super().__init__(name, **kwargs)

        self.logger = logging.getLogger("main_logger.C3000SyringePump")

        self.port = port
        self.clockwise = clockwise
        self.resolution = resolution

        self.device = C3000SyringePump(
            device_name=name,
            connection_mode=connection_mode,
            address=address,
            port=port,
            switch_address=switch_address,
            syringe_size=max_volume,
            resolution=resolution,
            valve_type=valve_type,
        )

    def connect(self):
        if self.port not in CONNECTIONS:
            self.logger.debug(f"Openning new connection on port {self.port}.")
            self.device.connect()
            CONNECTIONS[self.port] = self.device.connection
        else:
            self.logger.debug(f"Reusing connection on port {self.port}.")
            self.device.connection = CONNECTIONS[self.port]

    def disconnect(self):
        if self.port in CONNECTIONS:
            self.logger.debug(f"Closing connection on port {self.port}.")
            self.device.disconnect()
            del CONNECTIONS[self.port]
        else:
            self.logger.debug(f"No connection on port {self.port}.")
    
    def initialize_device(self):
        """
        Smart initiliazes syringe pump:
            Sets resolution first
            Initializes
        """
        self.device.set_resolution_mode(self.resolution)
        self.device.initialize_device()

    def wait_until_ready(self):
        """Waits until the device is ready. Waits until addition
        is done before performing
        """
        while not self.device.is_idle():
            self.logger.debug("Device is ready.")
            time.sleep(0.1)

    def volume_to_step(self, volume_in_ml):
        """Converts volume specified to number of steps

        Returns:
            float -- steps
        """
        self.steps_per_ml = int(self.device.number_of_steps / self.device._syringe_size)

        return int(round(volume_in_ml * self.steps_per_ml))

    def execute(self, cmd, volume, speed, **kwargs):
        super().execute(cmd, volume=volume, speed=speed, **kwargs)

        # Convert to increments
        increments = self.volume_to_step(volume)

        # Convert mL/min to increments/s
        velocity = int(speed * self.steps_per_ml / 60)

        # Dispense
        if cmd[0] == "source":
            self.device.dispense(increments=increments, speed=velocity)
        # Aspirate
        elif cmd[0] == "sink":
            self.device.withdraw(increments=increments, speed=velocity)

        elif cmd[0] == "route":
            _, port_in, port_out = cmd
            port = port_out if port_in == -1 else port_in
            # Add prefix for clockwise or counterclockwise
            # direction in triconts
            if self.clockwise:
                position = "I" + str(port)
            else:
                position = "O" + str(port)
            # Execute
            self.device.set_valve_position(requested_position=position)


class AbstractTricontRotaryValve(ChemputerDevice):
    @property
    def capabilities(self):
        route_ops = [
            ("route", -1, 1),
            ("route", -1, 2),
            ("route", -1, 3),
            ("route", -1, 4),
            ("route", -1, 5),
            ("route", -1, 6),
            ("route", 1, -1),
            ("route", 2, -1),
            ("route", 3, -1),
            ("route", 4, -1),
            ("route", 5, -1),
            ("route", 6, -1),
        ]

        pump_ops = ["pump", ("sink", 0), ("source", 0)]

        return route_ops + pump_ops


class SimTricontRotaryValve(AbstractTricontRotaryValve):
    def __init__(
        self,
        name=None,
        port=None,
        address=None,
        connection_mode=None,
        switch_address=None,
        valve_type: str = "6PORT_DISTR",
        **kwargs,
    ):

        self.name = name
        self.logger = logging.getLogger("main_logger.sim_logger")

        self.device = C3000SyringePump(
            device_name=name,
            connection_mode=connection_mode,
            address=address,
            port=port,
            valve_type=valve_type,
            switch_address=switch_address,
        )

        self.device = True

    def execute(self, cmd, **kwargs):
        super().execute(cmd, **kwargs)


class TricontRotaryValve(AbstractTricontRotaryValve):

    def __init__(
        self,
        name=None,
        port=None,
        address=None,
        connection_mode=None,
        switch_address=None,
        valve_type: str = "6PORT_DISTR",
        clockwise: bool = True,
        **kwargs,
    ):

        super().__init__(
            port,
            address,
            connection_mode,
            switch_address,
            clockwise=True,
            name=None,
            valve_type=str,
            **kwargs,
        )

        self.logger = logging.getLogger("main_logger.C3000SyringePump")

        self.port = port
        self.clockwise = clockwise

        self.device = C3000SyringePump(
            device_name=name,
            connection_mode=connection_mode,
            address=address,
            port=port,
            valve_type=valve_type,
            switch_address=switch_address,
        )

    def connect(self):
        if self.port not in CONNECTIONS:
            self.logger.debug(f"Openning new connection on port {self.port}.")
            self.device.connect()
            CONNECTIONS[self.port] = self.device.connection
        else:
            self.logger.debug(f"Reusing connection on port {self.port}.")
            self.device.connection = CONNECTIONS[self.port]

    def initialize_device(self):
        self.device.initialize_device()

    def wait_until_ready(self):
        """Waits until the device is ready. Waits until addition is done
        before performing"""
        while not self.device.is_idle():
            self.logger.debug("Device is ready.")
            time.sleep(0.1)

    def execute(self, cmd, volume, speed, **kwargs):
        # Speed nad volume are needed, because pump and syringe are together
        super().execute(cmd, **kwargs)

        if cmd[0] == "route":
            _, port_in, port_out = cmd
            port = port_out if port_in == -1 else port_in
            # Add prefix for clockwise or counterclockwise
            # direction in triconts
            if self.clockwise:
                position = "I" + str(port)
            else:
                position = "O" + str(port)

            # Execute
            self.device.set_valve_position(requested_position=position)
