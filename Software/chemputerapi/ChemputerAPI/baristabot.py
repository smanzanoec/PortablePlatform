import time
from typing import Optional, Union

from commanduinolabware import CommanduinoLabware

from .device import ChemputerDevice


class BaristaBotPneumaticController(ChemputerDevice):
    """BaristaBotPneumaticController. Builds on
    PneumaticControllerWithPressureSensors to give barista bot specific methods.

    Methods:
        monitor_pressure: Monitor pressure on given channel in daemon process.
        wait_for_filtration: Wait until filtration is complete, depending on
            slope of pressure readings.
        wait_for_evaporation: Wait for evaporation to complete, depending on
            slope of pressure readings.
    """

    def __init__(
        self,
        device_name: str,
        connection_mode: str,
        address: Optional[str],
        port: Union[str, int],
        simulation: bool = False,
    ) -> None:

        # Set up name and logger
        super().__init__(device_name)

        # Baristabot configuration.
        # CH1-CH3 belongs --> nitrogen solenoids
        # CH4-CH6 --> vacuum solenoids
        # CH11 is the micropump (baristabot_v1)
        # CH9 is stirrer
        # CH7 and CH8 (PWM) are for the vacuum pump (baristabot_v2)
        # CH10 is the recirculation pump
        self.channel_commands = {
            1: ("CH1", "CH4", "CH7", "CH8"),
            2: ("CH2", "CH5", "CH7", "CH8"),
            3: ("CH3", "CH6", "CH7", "CH8"),
            4: ("CH10",),
            5: ("CH9",),
            6: ("CH7",),
            7: ("CH8",),
        }

        # Create configuration for Commanduino
        # IO config
        config = {"ios": [], "devices": {}}
        config["ios"].append(
            {"type": connection_mode, "address": address, "port": str(port)}
        )
        # Devices config
        for output in self.channel_commands.values():
            for channel in output:
                config["devices"][channel] = {"command_id": channel}
        self.logger.debug("Commanduino config for pneumatic panel: %s", config)

        # if not simulation:
        self.device = CommanduinoLabware(
            name=self.name,
            connection_mode=None,
            address=None,
            port=None,
            config=config,
            simulation=simulation,
        )
        self.reset_channels()

    def switch_vacuum(self, channel: int, pump_pwm: Optional[int] = 255) -> None:
        """
        Brings everything to the vacuum line. Switches on
        vacuum valce, inert gas valve and pump

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8.
        """
        self.logger.info(f"Switching channel {channel} to vacuum.")

        # Turn off inert gas valve, vacuum valve and pump
        self.device.write_analog(self.channel_commands[channel][0], 255)
        time.sleep(0.05)
        self.device.write_analog(self.channel_commands[channel][1], 255)
        time.sleep(0.05)
        self.device.write_analog(self.channel_commands[channel][2], 255)
        time.sleep(0.05)
        self.device.write_analog(self.channel_commands[channel][3], pump_pwm)
        time.sleep(0.05)

    def switch_nitrogen(self, channel: int) -> None:
        """
        Brings everything back to inert gas line. Switches off
        vacuum and inert gas valves

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8.
        """
        self.logger.info(f"Switching channel {channel} to nitrogen.")

        # Turn off inert gas valve, vacuum valve and pump
        self.device.write_analog(self.channel_commands[channel][0], 0)
        time.sleep(0.05)
        self.device.write_analog(self.channel_commands[channel][1], 0)
        time.sleep(0.05)
        self.device.write_analog(self.channel_commands[channel][2], 0)
        time.sleep(0.05)

    def switch_empty(self, channel: int, on=True) -> None:
        """
        Switches inert gas valve to empty line

        Args:
            channel (int): Channel to turn on/off valve. Integer 1-8.
            on (bool): True or False for pump to be on. Defaults to on
        """
        if on:
            self.logger.info(
                f"Switching ON valve to inert gas line in channel {channel}"
            )
            self.device.write_analog(self.channel_commands[channel][0], 255)
            time.sleep(1)
        else:
            self.logger.info(
                f"Switching OFF valve to inert gas line in channel {channel}"
            )
            self.device.write_analog(self.channel_commands[channel][0], 0)
            time.sleep(1)

    def switch_pump(self, on: bool = True) -> None:
        """
        Switches the pump on or off

        Args:
            on (bool): True or False for pump to be on. Defaults to on
        """
        # If on, turn on the pump (CH11 in BB)
        if on:
            self.logger.info("Switching pump ON.")
            self.device.write_analog("CH7", 255)
            time.sleep(0.05)
            self.device.write_analog("CH8", 255)
        # else turn the off the pump (CH11 in BB)
        else:
            self.logger.info("Switching pump OFF.")
            self.device.write_analog("CH8", 0)
            time.sleep(0.05)
            self.device.write_analog("CH7", 0)


    def switch_stirrer(self, on: bool = True, pwm: Optional[int] = 70) -> None:
        """
        Switches the fan stirrer on for reagants

        Args:
            on (bool): True or False for pump to be on. Defaults to on
        """
        # If on, turn on the fan (CH12 in BB)
        if on:
            self.logger.info("Switching stirring ON.")
            # Kick start the fan
            self.device.write_analog(self.channel_commands[5][0], 30)
            # time.sleep(1)
            # # Turn it off to align the magnet
            # self.device.write_analog(self.channel_commands[5][0], 0)
            # time.sleep(5)
            # # Change to actual stirring speed
            # self.device.write_analog(self.channel_commands[5][0], pwm)
        # else turn the off the fan (CH12 in BB)
        else:
            self.logger.info("Switching stirring OFF.")
            self.device.write_analog(self.channel_commands[5][0], 0)

    def start_temperature_regulation(self) -> None:
        """
        Turns on/off recirculation pump.

        Args:
            on (bool): True/False. Defaults to True.
        """

        self.logger.info("Starting recirculation pump")

        # Turn on peristaltic pump (CH10 in BB), with 100 PWM
        self.device.write_analog(self.channel_commands[4][0], 100)

    def stop_temperature_regulation(self) -> None:
        """
        Turns off recirculation pump.

        Args:
            on (bool): True/False. Defaults to True.
        """
        self.logger.info("Stopping recirculation pump")

        # Turn off peristaltic pump (CH10 in BB), with 100 PWM
        self.device.write_analog(self.channel_commands[4][0], 0)

    def reset_channels(self) -> None:
        """
        Resets all channels in the sensorhub
        """
        self.logger.info("Resetting all channels")

        # Turn all channels to nitrogen input
        for channel in range(1, 4):
            self.device.write_analog(self.channel_commands[channel][0], 0)
            time.sleep(0.05)
            self.device.write_analog(self.channel_commands[channel][1], 0)
            time.sleep(0.05)
            self.device.write_analog(self.channel_commands[channel][2], 0)
            time.sleep(0.05)

        for channel in range(4, 6):
            self.device.write_analog(self.channel_commands[channel][0], 0)
            time.sleep(0.05)


    def disconnect(self) -> None:
        """
        Resets all channels and disconnects the device.
        """
        self.reset_channels()
        super().disconnect()
