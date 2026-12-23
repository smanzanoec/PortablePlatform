"""
Chemputer API for the environment conditions sensor.

The implementation is based on the MCP9600 sensor connected to the SensorHub
board via i2c switch. See details in the corresponding section of the
Commanduino Library (https://github.com/croningp/commanduino).
"""

import threading
import time
from typing import Optional, Union

from commanduinolabware import CommanduinoLabware

from ..device import ChemputerDevice
from .utils import check_channel


class MCP9600Thermocouple(ChemputerDevice):
    """Controller class for thermocuple sensor.

    Implementation is based on using the Commanduino Library and connecting the
    sensor via i2c.

    Args:
        connection_mode (str): Connection mode of the SensorHub board.
        address (str, Optional): IP address for the SensorHub board.
        port (Union[str, int]): TCP- or serial port for the SensorHub
            communication.
        simulation (bool): If running in simulation mode.
        channel (int, optional): I2C channel on the SensorHub board. If None,
            assuming the sensor is directly connected to the Arduino, so no
            channel switch is performed.
    """

    def __init__(
        self,
        device_name: str,
        connection_mode: str,
        address: Optional[str],
        port: Union[str, int],
        simulation: bool = False,
        channel: Optional[int] = None,
    ) -> None:

        super().__init__(device_name)

        # configuration for Commanduino
        config = {"ios": [], "devices": {}}
        config["ios"].append(
            {
                "type": connection_mode,
                "address": address,
                "port": str(port),
            }
        )

        # Device config
        config["devices"] = {
            "mcp9600": {"command_id": "MCP9600"}  # device name taken from demo.json
        }

        # Channel for i2c communication using i2c switch
        # e.g. PCA9548A on SensorHub
        self.channel = channel

        # If channel was given, assuming i2c switch is in use
        # So adding it to devices
        if self.channel is not None:
            config["devices"].update({"i2c_mux": {"command_id": "MUX"}})

        if not simulation:
            self.device = CommanduinoLabware(
                name=self.name,
                connection_mode=None,
                address=None,
                port=None,
                config=config,
                simulation=simulation,
            )

            if self.channel:
                self.device.i2c_mux_channels_on(self.channel)
            self._pause_after_read = 1.0

            # Initialize background read thread
            self._read_thread = threading.Thread(target=self.read_thread_target)
            self._background_read_stop_event = threading.Event()

    def initialize_device(self) -> None:
        """Start taking sensor readings in background thread. The reason for
        doing this rather than just taking readings when they are required, is
        that the frequency at which readings are taken affects the readings.
        Therefore, by taking them at a regular interval, and supplying them
        when necessary, readings are stabilized.
        """
        # self._read_thread.start()

    def read_thread_target(self) -> None:
        """Continuously take readings at a regular interval. Stop if the stop
        event is set.
        """
        while True:
            if self._background_read_stop_event.is_set():
                return
            try:
                self.logger.debug("Reading thermocouple:......")
                self._thermocouple = self.actually_take_reading()
            except Exception:
                self.logger.debug("Error reading MCP9600 sensor")
            time.sleep(self._pause_after_read)

    def stop_background_readings(self) -> None:
        """Stop taking background sensor readings. There is no real reason you
        would ever want to do this, but including it here just in case
        it's ever needed for testing / development.
        """
        if self.simulation:
            return
        self._background_read_stop_event.set()
        self._read_thread.join()

    def take_thermocouple_reading(self) -> float:
        """Get the latest readings."""
        return self._thermocouple

    def take_ambient_reading(self) -> float:
        """Get the latest readings."""
        return self._ambient

    def take_adc_reading(self) -> float:
        """Get the latest readings."""
        return self._adc

    def actually_take_reading(self) -> float:
        """Takes reading of the thermocouple (hoj junction),
        ambient (cold junction), and raw ADC voltage"""

        thermocouple = self.get_thermocouple()


        return thermocouple

    @check_channel
    def get_thermocouple(self) -> float:
        """Get the thermocouple readings.

        Returns:
            Float: temperature in Celcius.
        """

        return self.device.mcp9600.get_thermocouple()

    @check_channel
    def get_ambient(self) -> float:
        """Get the ambient temperature readings.

        Returns:
            Float: temperature in Celsius.
        """

        return self.device.mcp9600.get_ambient()

    @check_channel
    def get_adc(self) -> float:
        """Get the raw ADC voltage readings.

        Returns:
            Float: ADC in V.
        """

        return self.device.mcp9600.get_adc()

    def disconnect(self) -> None:
        """Stops the thread to allow for a proper disconnection"""
        self.stop_background_readings()
        super().disconnect()
