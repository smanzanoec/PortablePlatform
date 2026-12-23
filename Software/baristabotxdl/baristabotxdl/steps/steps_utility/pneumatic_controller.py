# External
import time
import math
from collections.abc import Sequence
from typing import Callable, Optional

import numpy as np
from loguru import logger
from networkx import MultiDiGraph
from scipy.stats import linregress

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.steps.base_steps import AbstractBaseStep, AbstractDynamicStep, AbstractStep, Step
from xdl.steps.templates import AbstractTransferStep
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

from baristabotxdl.constants import (
    MONITORING_TIME_INTERVAL,
    TRANSFER_TIME_INTERVAL,
    PRESSURE_SENSOR_CLASSES,
)

# Relative
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import (
    CMove,
    CResetChannels,
    CSetRecordingSpeed,
    CStartChiller,
    CStopChiller,
    CSwitchArgon,
    CSwitchEmpty,
    CSwitchPump,
    CSwitchVacuum,
    CVolumeTracking,
    CWait,
    GetSensorReadings,
    SetSensor,
    CAskContinue,
)
from baristabotxdl.steps.steps_utility import StartStir, StopStir
from baristabotxdl.utils.execution import (
    get_last_reactionware,
    get_pneumatic_controller,
    get_reactionware_tree,
    get_vessel_type,
    get_trap_waste,
    get_waste_vessel,
)
from baristabotxdl.utils.prop_limits import PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT


class SwitchVacuum(ChemputerStep, AbstractStep):
    """Supply given cartridge with vacuum using PneumaticController.

    Args:
        vessel (str): Vessel to supply with vacuum.
        port (str): Port of vessel to supply with vacuum (Chemputer related).
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
        pump_pwm (int): PWM value for the micropump. Defaults to 255
    """

    DEFAULT_PROPS = {"pump_pwm": 255}

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
    ]

    PROP_TYPES = {
        "vessel": str,
        "pump_pwm": int,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
    }

    PROP_LIMITS = {
        "pneumatic_controller_port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        pump_pwm: int = "default",
        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                pump_pwm=self.pump_pwm,
            ),
        ]
        return steps


class SwitchArgon(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        pressure_sensor (str): Sensor used to track stabilization.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {"stabilize": "True"}

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
    ]

    PROP_TYPES = {
        "vessel": str,
        "pressure_sensor": str,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
        "stabilize": bool,
    }

    PROP_LIMITS = {
        "pneumatic_controller_port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        stabilize: bool = "default",
        # Internal properties
        pressure_sensor: Optional[str] = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pressure_sensor:
            for node in graph.nodes:
                if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                    self.pressure_sensor = node
                    break

        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """

        if self.stabilize:
            steps = [
                CSwitchArgon(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                ),
                # After swicth wait to refill with inert gas
                WaitForStabilization(pressure_sensor=self.pressure_sensor),
            ]
        else:
            steps = [
                CSwitchArgon(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                )
            ]

        return steps


class SwitchEmpty(ChemputerStep, AbstractStep):
    """Supply given cartridge with vacuum using PneumaticController.

    Args:
        vessel (str): Vessel to supply with vacuum.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        "on": True,
    }

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
    ]

    PROP_TYPES = {
        "vessel": str,
        "on": bool,
        "pressure_sensor": str,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
    }

    PROP_LIMITS = {
        "pneumatic_controller_port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        on: bool = "default",
        # Internal properties
        pressure_sensor: str = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pressure_sensor:
            for node in graph.nodes:
                if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                    self.pressure_sensor = node
                    break

        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        # If cutting inert gas supply
        if self.on:
            steps = [
                CSwitchEmpty(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    on=self.on,
                )
            ]
        # If gas is back on, wait for stabilization before continuing
        else:
            steps = [
                CSwitchEmpty(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    on=self.on,
                ),
                # After swicth wait to refill with inert gas
                WaitForStabilization(pressure_sensor=self.pressure_sensor),
            ]
        return steps


class StartCool(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pressure (str): Argon pressure. 'high' or 'low'. Defaults to 'low'.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
    ]

    PROP_TYPES = {
        "vessel": str,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
    }

    PROP_LIMITS = {
        "pneumatic_controller_port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CStartChiller(pneumatic_controller=self.pneumatic_controller)]


class StopCool(ChemputerStep, AbstractStep):
    """Stop the recirculation pump using BaristabotPneumaticController.

    Args:
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
    """

    INTERNAL_PROPS = [
        "pneumatic_controller",
    ]

    PROP_TYPES = {
        "pneumatic_controller": str,
    }

    PROP_LIMITS = {}

    def __init__(
        self,
        # Internal properties
        pneumatic_controller: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, _ = get_pneumatic_controller(graph)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CStopChiller(pneumatic_controller=self.pneumatic_controller)]


class BubbleSolution(ChemputerStep, AbstractStep):
    """Supply given vessel with vacuum to bubble inert gas thorugh its
    solution using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
        waiting_time (float): time to bubble the solution
    """

    INTERNAL_PROPS = []

    DEFAULT_PROPS = {
        "pulse": False,
        "pulse_time": "1 seconds",
        "sleep_time": "30 seconds",
    }

    PROP_TYPES = {
        "vessel": str,
        "waiting_time": float,
        "pulse": bool,
        "pulse_time": float,
        "sleep_time": float,
    }

    PROP_LIMITS = {}

    def __init__(
        self,
        vessel: str,
        waiting_time: float,
        pulse: Optional[bool] = "default",
        pulse_time: Optional[float] = "default",
        sleep_time: Optional[float] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if self.pulse:
            steps = [
                WaitWhilePulse(
                    vessel=self.vessel,
                    time=self.waiting_time,
                    pulse_time=self.pulse_time,
                    sleep_time=self.sleep_time,
                )
            ]
            return steps
        else:
            steps = [
                SwitchVacuum(vessel=self.vessel),
                CWait(time=self.waiting_time),
                SwitchArgon(vessel=self.vessel),
            ]

            return steps


class Pulse(ChemputerStep, AbstractDynamicStep):
    """Applies vacuum pulses to given cartrdige for the specified amount of time
    Args:
        vessel (str): Vessel to apply vacuum to
        time (float): Time for vacuum pulses
        sleep_time (float): Sleeping time in between pulses
        pulse_time (float): How long vacuum pulses last
        end_time (float): What time is the pulse is suppose to end
    """

    DEFAULT_PROPS = {
        "pulse_time": "3 seconds",
        "sleep_time": "10 seconds",
    }

    INTERNAL_PROPS = []

    PROP_TYPES = {
        "vessel": str,
        "time": float,
        "sleep_time": float,
        "pulse_time": float,
    }

    FINISH = 0  # Finish successfully
    PULSES = 1  # Continue doing pulses
    WAITING = 2  # Check if timer is done

    def __init__(
        self,
        vessel: str,
        time: float,
        pulse_time: float = "default",
        sleep_time: float = "default",
        **kwargs,
    ) -> None:

        super().__init__(locals())

        self.continue_options = {
            self.FINISH: lambda: [],
            self.PULSES: self.continue_pulses,
            self.WAITING: self.continue_waiting,
        }

        self.reset()

    def reset(self):
        """Reset all instance variables.

        Args:
        """

        self.done = False
        self._start_time = None

    def on_start(self) -> list[Step]:
        """Reset variables.

        Continue with pulses

        Returns:
            List[Step]:
        """
        self.continue_option = self.PULSES

        return []

    def on_continue(self) -> Optional[list[Step]]:
        """Either finish, check timing, or apply vacuum pulses.

        Returns:
            Optional[List[Step]]: Read conductivity or withdraw liquid if not
                                not finished, else []
        """
        if not self._start_time:
            self._start_time = time.time()

        return self.continue_options[self.continue_option]() if not self.done else []

    def continue_waiting(self) -> list[Step]:
        """"""
        self.continue_option = self.PULSES

        time_elapsed = time.time() - self._start_time
        if round(time_elapsed) >= round(self.time):
            self.done = True

        return [CWait(time=self.sleep_time)]

    def continue_pulses(self) -> list[Step]:
        """Initial conductivity sensor reading.

        Returns:
            List[Step]: Conductivity reading steps
        """

        self.continue_option = self.WAITING

        time_elapsed = time.time() - self._start_time
        if round(time_elapsed) >= round(self.time):
            self.done = True

        steps = [
            SwitchVacuum(vessel=self.vessel),
            CWait(self.pulse_time),
            SwitchArgon(vessel=self.vessel, stabilize=False),
        ]
        return steps

    def on_finish(self) -> list[Step]:
        """Transfer detected change detected. Send phases where they are
        supposed to go.

        Returns:
            List[Step]: Reset channel to inert gas
        """
        return []


class WaitWhilePulse(ChemputerStep, AbstractStep):
    """Wait for given time.

    Args:
        time (int): Time in seconds
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    INTERNAL_PROPS = ["pneumatic_controller", "pneumatic_controller_port"]

    DEFAULT_PROPS = {
        "wait_recording_speed": 2000,
        "after_recording_speed": 14,
    }

    PROP_TYPES = {
        "vessel": str,
        "time": float,
        "pulse_time": float,
        "sleep_time": float,
        "wait_recording_speed": int,
        "after_recording_speed": int,
        "pneumatic_controller": str,
        "pneumatic_controller_port": int,
    }

    PROP_LIMITS = {
        "time": TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float,
        pulse_time: float,
        sleep_time: float,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        wait_recording_speed: Optional[int] = "default",
        after_recording_speed: Optional[int] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CSetRecordingSpeed(self.wait_recording_speed),
            Pulse(
                vessel=self.vessel,
                time=self.time,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time,
            ),
            CSetRecordingSpeed(self.after_recording_speed),
        ]


class Transfer(ChemputerStep, AbstractTransferStep):
    """Transfer liquid in bewteen nodes, if it is a reactionware node,
    apply vacuum, otherwise use CMove.

    Args:
        from_vessel (str): vessel where solution is currently in
        to_vessel (str): vessel where solution is going to be
        time (float): if transfer is timed instead of detected,

        previous_modules (list): Modules connected before to_vessel
        ports_pm (list): Pneuamtic manifold ports of previous modules
        foward_modules (list): Modules connected after to_vessel
        ports_foward (list): Pneuamtic manifold ports of previous modules
        stir (bool): If stirring is on while transferrin. Default to True
        stir_speed (float): If stirring, speed in RPM

        pulse_transfer (bool): If a pulse transferred is required. Defaults to False
        pulse_time (float): Time vacuum is on for to_vessel during pulse transfer
        sleep_time (float): Time vacuum is off for to_vessel during pulse transfer

        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        "pulse_transfer": False,
        "stir_speed": "500 RPM",
        "stir": False,
        "pulse_time": "1.1 seconds",
        "sleep_time": "2 seconds",
        # Mandatory default props
        "viscous": False,
        "time": None,
        "volume": None,
        "amount": None,
        "rinsing_solvent": None,
        "rinsing_volume": None,
        "rinsing_repeats": None,
        "solid": False,
    }

    PROP_TYPES = {
        "from_vessel": VESSEL_PROP_TYPE,
        "to_vessel": VESSEL_PROP_TYPE,
        "time": float,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
        "previous_modules": list[str],
        "ports_pm": list[str],
        "foward_modules": list[str],
        "ports_foward": list[str],
        "stir_speed": float,
        "pulse_transfer": bool,
        "stir": bool,
        "pulse_time": float,
        "sleep_time": float,
        "pressure_sensor": str,
        "from_vessel_type": str,
        "to_vessel_type": str,
        # Mandatory variables
        "volume": float,
        "amount": str,
        "viscous": bool,
        "rinsing_solvent": REAGENT_PROP_TYPE,
        "rinsing_volume": float,
        "rinsing_repeats": int,
        "solid": bool,
        "last_cartridge": str,
    }

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
        "previous_modules",
        "ports_pm",
        "foward_modules",
        "ports_foward",
        "pulse_transfer",
        "stir",
        "from_vessel_type",
        "to_vessel_type",
    ]

    PROP_LIMITS = {
        "pneumatic_controller_port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        # Mandatory props
        "volume": VOLUME_PROP_LIMIT,
        "time": TIME_PROP_LIMIT,
        "rinsing_volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        # Mandatory to be used
        self,
        from_vessel: VESSEL_PROP_TYPE,
        to_vessel: VESSEL_PROP_TYPE,
        time: Optional[float] = None,
        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        previous_modules: list[str] = None,
        ports_pm: list[str] = None,
        foward_modules: list[str] = None,
        ports_foward: list[str] = None,
        stir: bool = "default",
        stir_speed: float = "default",
        pressure_sensor: Optional[str] = None,
        pulse_transfer: Optional[bool] = "default",
        pulse_time: Optional[float] = "default",
        sleep_time: Optional[float] = "default",
        from_vessel_type: Optional[str] = None,
        to_vessel_type: Optional[str] = None,
        # Mandatory to be None
        volume: Optional[float] = "default",
        amount: Optional[str] = "default",
        viscous: Optional[bool] = "default",
        rinsing_solvent: Optional[REAGENT_PROP_TYPE] = "default",
        rinsing_volume: Optional[float] = "default",
        rinsing_repeats: Optional[int] = "default",
        solid: Optional[bool] = "default",
        last_cartridge: Optional[str] = None,
        **kwargs,
    ) -> None:

        self.reactionware = False

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.to_vessel)

        if not self.pressure_sensor:
            for node in graph.nodes:
                if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                    self.pressure_sensor = node
                    break

        if not self.previous_modules:
            (
                self.previous_modules,
                self.ports_pm,
                self.foward_modules,
                self.ports_foward,
            ) = get_reactionware_tree(graph, self.to_vessel)

        if self.from_vessel == "reactor":
            self.time = "20 seconds"

        # Obtain the vessel if not defined
        self.from_vessel_type = get_vessel_type(graph, self.from_vessel)
        self.to_vessel_type = get_vessel_type(graph, self.to_vessel)

        reactionware_classes = ["reactionware filter", "reactionware reactor"]
        if self.from_vessel_type and self.to_vessel_type in reactionware_classes:
            self.reactionware = True

        if not self.last_cartridge:
            self.last_cartridge = get_last_reactionware(graph, self.from_vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []

        # Start stirring
        if self.stir:
            steps.append(StartStir(vessel=self.to_vessel, stir_speed=self.stir_speed))

        # Stop Stir before transfer
        else:
            steps.append(StopStir(vessel=self.to_vessel))

        if not self.reactionware:
            steps += self.get_flask_transfer()
            return steps

        # Pulse transfer
        if self.pulse_transfer:
            steps += self.get_pulse_transfer_steps()
        # Get steps for transfer to collector
        elif self.last_cartridge == self.to_vessel:
            steps += self.get_last_cartridge_steps()
        # Get steps turning off vacuum on multiple cartrdiges
        else:
            steps += self.get_neighbor_port_steps()
        steps += self.get_volume_tracking_step()

        return steps

    def get_flask_transfer(self) -> list[Step]:
        """Get the list of steps/base steps to execute a transfer from a
        flask to anywhere.

        Returns:
            List[Step]: Steps to execute.
        """
        if not self.volume:
            self.volume = "all"

        return [
            CMove(
                from_vessel=self.from_vessel,
                to_vessel=self.to_vessel,
                volume=self.volume,
            )
        ]

    def get_volume_tracking_step(self) -> list[Step]:
        """Step used to track volume when transfer from cartridge to
        cartrdige.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CVolumeTracking(from_vessel=self.from_vessel, to_vessel=self.to_vessel)]

    def get_pulse_transfer_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute a pulse transfer
        in between cartridges.

        Returns:
            List[Step]: Steps to execute.
        """
        substeps = [CResetChannels(pneumatic_controller=self.pneumatic_controller)]

        if not self.time:
            substeps.extend(
                [
                    # Change interval reading to 1 second
                    SetSensor(reading_interval=TRANSFER_TIME_INTERVAL),
                    # Track pulse transfer
                    PulseTransfer(
                        vessel=self.vessel,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    ),
                ]
            )

            return substeps

        else:
            substeps.extend(
                [
                    # Change interval reading to 1 second
                    SetSensor(reading_interval=TRANSFER_TIME_INTERVAL),
                    # Track pulse transfer
                    Pulse(
                        vessel=self.vessel,
                        time=self.time,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    ),
                ]
            )

            return substeps

    def get_neighbor_port_steps(self) -> list[Step]:
        """Get the list steps to execute when multiple cartrdiges need
        to be under vacuum.

        Returns:
            List[Step]: Steps to execute.
        """
        subssteps = [CResetChannels(pneumatic_controller=self.pneumatic_controller)]

        if self.ports_foward:
            if self.time:
                # Increse reading speed from sensors
                subssteps.append(
                    SetSensor(
                        sensor=self.pressure_sensor,
                        reading_interval=TRANSFER_TIME_INTERVAL,
                    )
                )
                # Tur off nitrogen input in all modules after (to_vessel)
                for port in self.ports_foward:
                    subssteps.append(
                        CSwitchEmpty(
                            pneumatic_controller=self.pneumatic_controller,
                            port=port,
                        )
                    )
                # Swicth vacuum in (to_vessel) to detect transfer
                subssteps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                        pump_pwm=255,
                    )
                )
                # Wait for a specified time
                subssteps.append(CWait(time=self.time))
                # Turn on nitrogen input in all modules after (to_vessel)
                for port in reversed(self.ports_foward):
                    subssteps.append(
                        CSwitchEmpty(
                            pneumatic_controller=self.pneumatic_controller,
                            port=port,
                            on=False,
                        )
                    )
                # Swicth off pump in (to_vessel)
                subssteps.append(
                    CSwitchPump(
                        pneumatic_controller=self.pneumatic_controller,
                        on=False,
                    )
                )
                # Tur on nitrogen input in (to_vessel)
                subssteps.append(
                    CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                    )
                )
                # After swicth wait to refill with inert gas
                subssteps.append(
                    WaitForStabilization(pressure_sensor=self.pressure_sensor)
                )
                # Increse reading speed from sensors
                subssteps.append(
                    SetSensor(
                        sensor=self.pressure_sensor,
                        reading_interval=MONITORING_TIME_INTERVAL,
                    )
                )

                return subssteps
            # if transfer has to be monitored
            else:
                # Increse reading speed from sensors
                subssteps.append(
                    SetSensor(
                        sensor=self.pressure_sensor,
                        reading_interval=TRANSFER_TIME_INTERVAL,
                    )
                )
                # Tur off nitrogen input in all modules after (to_vessel)
                for port in self.ports_foward:
                    subssteps.append(
                        CSwitchEmpty(
                            pneumatic_controller=self.pneumatic_controller,
                            port=port,
                        )
                    )
                # Wait until the transfer is determined by the pressure sensors
                subssteps.append(
                    WaitForTransfer(
                        sensor=self.pressure_sensor,
                        target=self.to_vessel,
                        time_interval=TRANSFER_TIME_INTERVAL,
                        pneumatic_controller=self.pneumatic_controller,
                        pneumatic_controller_port=self.pneumatic_controller_port,
                    )
                )

                # Turn on nitrogen input in all modules after (to_vessel)
                for port in reversed(self.ports_foward):
                    subssteps.append(
                        CSwitchEmpty(
                            pneumatic_controller=self.pneumatic_controller,
                            port=port,
                            on=False,
                        )
                    )
                # Swicth on empty in (to_vessel)

                subssteps.append(
                    CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                        on=True,
                    )
                )

                # Swicth off pump in (to_vessel)
                subssteps.append(
                    CSwitchPump(
                        pneumatic_controller=self.pneumatic_controller,
                        on=False,
                    )
                )
                # # Tur on nitrogen input in (to_vessel)
                # subssteps.append(
                #         CSwitchArgon(
                #             pneumatic_controller=self.pneumatic_controller,
                #             port=self.pneumatic_controller_port))

                # After swicth wait to refill with inert gas
                subssteps.append(
                    WaitForStabilization(pressure_sensor=self.pressure_sensor)
                )

                # Increse reading speed from sensors
                subssteps.append(
                    SetSensor(
                        sensor=self.pressure_sensor,
                        interval=MONITORING_TIME_INTERVAL,
                    )
                )

                return subssteps
        else:
            return subssteps

    def get_last_cartridge_steps(self) -> list[Step]:
        """Get the list steps to execute when the transfer is to the
        last cartrdige.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [CResetChannels(pneumatic_controller=self.pneumatic_controller)]

        # Timed transfer
        if self.time:
            steps = [
                # Increse reading speed from sensors
                SetSensor(
                    sensor=self.pressure_sensor,
                    reading_interval=TRANSFER_TIME_INTERVAL,
                ),
                # Swicth vacuum in (to_vessel) 200 to detect transfer
                CSwitchVacuum(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    pump_pwm=255,
                ),
                # Wait until the transfer is determined by the pressure sensors
                CWait(time=self.time),
                # Switch to inert gas in to_vessel module
                CSwitchArgon(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                ),
                # After swicth wait to refill with inert gas
                WaitForStabilization(pressure_sensor=self.pressure_sensor),
                # Increse reading speed from sensors
                SetSensor(
                    sensor=self.pressure_sensor,
                    reading_interval=MONITORING_TIME_INTERVAL,
                ),
            ]
            return steps
        # Monitor transfer
        else:
            steps.extend(
                [
                    # Increse reading speed from sensors
                    SetSensor(
                        sensor=self.pressure_sensor,
                        reading_interval=TRANSFER_TIME_INTERVAL,
                    ),
                    # Wait until the transfer is determined by the pressure sensors
                    WaitForTransfer(
                        sensor=self.pressure_sensor,
                        target=self.to_vessel,
                        time_interval=TRANSFER_TIME_INTERVAL,
                        pneumatic_controller=self.pneumatic_controller,
                        pneumatic_controller_port=self.pneumatic_controller_port,
                    ),
                    # Switch to inert gas in to_vessel module
                    CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                    ),
                    # After swicth wait to refill with inert gas
                    WaitForStabilization(pressure_sensor=self.pressure_sensor),
                    # Increse reading speed from sensors
                    SetSensor(
                        sensor=self.pressure_sensor,
                        reading_interval=MONITORING_TIME_INTERVAL,
                    ),
                ]
            )

            return steps


class PulseTransfer(ChemputerStep, AbstractDynamicStep):
    """Routine for transfering vessel contents by applyting vacuum
    pulses to the receiving vessel. The transfer is stopped whenever the
    pressure change is detected.

    Args:
        to_vessel (str): receiving vessel.
        pulse_time (float): time vacuum is on on receiving vessel/
        sleep_time (float): time in between vacuum pulses.
    """

    DEFAULT_PROPS = {
        "pulse_time": "2 seconds",
        "sleep_time": "10 seconds",
    }

    INTERNAL_PROPS = []

    PROP_TYPES = {
        "to_vessel": str,
        "pulse_time": float,
        "sleep_time": float,
    }

    SLOPES = []  # store slopes
    FINISH = 0  # Finish transfer succesfully
    PULSES = 1  # Continue pulses
    READ_PRESSURE = 2  # Continue reading pressures

    def __init__(
        self,
        to_vessel: str,
        pulse_time: float = "default",
        sleep_time: float = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

        self.continue_options = {
            self.FINISH: lambda: [],
            self.PULSES: self.continue_pulses,
            self.READ_PRESSURE: self.continue_read_pressure,
        }

        self.discriminant = self.default_discriminant()
        self.reset()

    def reset(self):
        """Reset all instance variables.

        Args:
        """

        # Thresholds for detecting transfer
        self.THRESHOLDS = [390]
        # Time (in seconds) for slope calculation
        self.TIMES = [1, 2, 3]
        self.readings = []
        self.slope_s3 = []
        self.continue_option = self.READ_PRESSURE
        self.done = False

    def default_discriminant(self, min_points=3) -> Callable[[Sequence[float]], bool]:
        """Factory method to return a customized discriminant function
        with the given properties.

        Args:
            min_points (int, optional): Minimum number of conductivity
                measurement before a phase change can occur. The same paramter
                dictates the window size for the moving average:
                `window_size = min_points - 2`.

        Returns:
            Callable: A (disciminant) function that takes a series of
                measurements and decides whether a phase change has occurred.
        """

        def discriminant(points: Sequence[float]) -> bool:
            """Discriminant function which analyses a series of readings
            from the pressure sensor for a step-change that is
            characteristic of a pulse transfer.

            Args:
                points (Sequence): All conductivity measurements performed so
                    far, with `points[0]` being the first measurement and
                    `points[-1]` the current one.

            Returns:
                bool: Whether transfer is complete (True) or not (False).
            """

            # Collect at least the number of data points specified in
            # 'min_points' before making a judgement.
            if len(points) < min_points:
                return False

            # 1) Calculate the slope for the change of in the pressures. It uses
            # the laste 3 readings available. At this point all the masurements should
            # be every 1 s, so the times are fixed to [1,2,3] for simplicity.
            slope_3 = round(linregress(self.TIMES, points)[0])
            self.SLOPES.append(slope_3)

            if len(self.SLOPES) < min_points:
                pass

            # 2) If it is passed the threshold then transfer is finished
            if slope_3 > self.THRESHOLDS[0]:
                return True
            else:
                # No transfer yet.
                return False

        return discriminant

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for exection.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check

        Raises:
            XDLError: Certain pieces of hardware were not found attached to
                        certain vessels
        """
        for node in graph.nodes:
            if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                self.pressure_sensor = node
                break

    def on_start(self) -> list[Step]:
        """Initial pressure sensor reading.

        Returns:
            List[Step]: Conductivity reading steps
        """

        self.continue_option = self.PULSES

        return [
            GetSensorReadings(
                number_readings=3,
                sensor=self.pressure_sensor,
                reading="pressure",
                on_reading=self.on_pressure_sensor_reading,
            )
        ]

    def on_continue(self) -> Optional[list[Step]]:
        """Either finish, take pressure reading, or apply vacuum pulses.

        Returns:
            Optional[List[Step]]: Read conductivity or withdraw liquid if not
                                not finished, else []
        """

        return self.continue_options[self.continue_option]() if not self.done else []

    def continue_read_pressure(self) -> list[Step]:
        """Continue reading pressure sensor.

        Returns:
            List[Step]: Conductivity reading steps
        """

        self.continue_option = self.PULSES

        return [
            GetSensorReadings(
                number_readings=3,
                reading="pressure",
                sensor=self.pressure_sensor,
                on_reading=self.on_pressure_sensor_reading,
            )
        ]

    def continue_pulses(self) -> list[Step]:
        """Continue applying pulses until transfer is detected.

        Returns:
            List[Step]: Pulses steps
        """

        self.continue_option = self.READ_PRESSURE

        return [
            SwitchVacuum(vessel=self.to_vessel),
            CWait(time=self.pulse_time),
            SwitchArgon(vessel=self.to_vessel, stabilize=False),
        ]

    def on_pressure_sensor_reading(self, reading: float):
        """Set the reading once received from the pressure sensor.

        Args:
            reading (float): Pressure sensor reading
        """
        reading = reading.tolist()
        reading = reading[0]

        # Readings have been already been defined
        if self.readings:
            # Add new reading to list of existing readings
            self.readings.append(reading)
            self.logger.info(f"Sensor reading is {self.readings[-1]}.")

            # Still transferring
            if not self.discriminant(self.readings[-3:]):
                self.logger.info("Not trasnferred yet.")

            # Transfer detected
            else:
                self.logger.info("Transferred!")
                self.done = True

        # Set current readings to new reading
        else:
            self.readings = [reading]

        time.sleep(self.time_interval)

    def on_finish(self) -> list[Step]:
        """Transfer detected change detected. Send phases where they are
        supposed to go.

        Returns:
            List[Step]: Reset channel to inert gas
        """
        return [SwitchArgon(vessel=self.to_vessel)]


class WaitForTransfer(ChemputerStep, AbstractDynamicStep):
    """Routin for transfering vessel contents by applyting vacuum to the
    receiving vessel. The transfer is stopped whenever the pressure
    change is detected.

    Args:
    """

    DEFAULT_PROPS = {}

    INTERNAL_PROPS = ["pneumatic_controller", "pneumatic_controller_port"]

    PROP_TYPES = {
        "sensor": str,
        "target": str,
        "time_interval": float,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
    }

    SLOPES = []  # store slopes
    FINISH = 0  # Finished succesfully
    READ_PRESSURE = 1  # Continue reading pressure
    ASK_CONFIRMATION = 2  # Ask user for confirmation

    def __init__(
        self,
        sensor: str = None,
        target: str = None,
        time_interval: float = 1.0,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:

        super().__init__(locals())

        self.continue_options = {
            self.FINISH: lambda: [],
            self.READ_PRESSURE: self.continue_read_pressure,
            self.ASK_CONFIRMATION: self.continue_ask_confirmation,
        }

        self.time_interval = time_interval
        self.discriminant = self.default_discriminant()
        self.reset()

    def reset(self):
        """Reset all instance variables.

        Args:
        """

        # Thresholds for detecting transfer
        self.THRESHOLDS = [2300, 3300]
        # Time (in seconds) for slope calculation
        self.TIMES = [self.time_interval * i for i in range(1, 4)]
        self.readings = []
        self.slope_s3 = []
        self.SLOPES = []
        self.continue_option = self.READ_PRESSURE
        self.done = False
        self._start_time = None

    def default_discriminant(self, min_points=3) -> Callable[[Sequence[float]], bool]:
        """Factory method to return a customized discriminant function
        with the given properties.

        Args:
            positive_edge (bool, optional): Detect phase change when
                conductivity measurement goes up.
            negative_edge (bool, optional): Detect phase change when
                conductivity measurment goes down.
            sensitivity (int, optional): How many standard deviations away from
                the window mean should a conductivity reading be to be
                interpreted as a phase change.
            min_points (int, optional): Minimum number of conductivity
                measurement before a phase change can occur. The same paramter
                dictates the window size for the moving average:
                `window_size = min_points - 2`.

        Returns:
            Callable: A (disciminant) function that takes a series of
                measurements and decides whether a phase change has occurred.
        """

        def discriminant(points: Sequence[float]) -> bool:
            """Discriminant function which analyses a series of readings
            from the conductivity sensor for a step-change that is
            characteristic of a phase change in liquid-liquid
            extraction.

            Args:
                points (Sequence): All conductivity measurements performed so
                    far, with `points[0]` being the first measurement and
                    `points[-1]` the current one.

            Returns:
                bool: Whether phase change has occurred (True) or not (False).
            """

            # Collect at least the number of data points specified in
            # 'min_points' before making a judgement.
            if len(points) < min_points:
                return False

            # 1) Calculate the slope for the change of in the pressures. It uses
            # the laste 3 readings available. The times are fixed to
            # [1,2,3] for simplicity.
            slope_3 = round(linregress(self.TIMES, points)[0])

            self.SLOPES.append(slope_3)

            if len(self.SLOPES) < min_points:
                return False
            else:
                self.slope_s3.append(round(linregress(self.TIMES, self.SLOPES[-3:])[0]))

            # 2) If it is passed the threshold then transfer is finished
            logger.info(f"Using target: {self.target}")
            if self.target == "collector":
                if self.SLOPES[-1] > self.THRESHOLDS[1]:
                    logger.info(f"Using thrshold: {self.THRESHOLDS[1]}")
                    return True
                else:
                    return False
            elif slope_3 > self.THRESHOLDS[0]:
                logger.info(f"Using thrshold: {self.THRESHOLDS[0]}")
                return True
            else:
                # No transfer yet.
                return False

        return discriminant

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        for node in graph.nodes:
            if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                self.pressure_sensor = node
                break

        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.target)

    def on_start(self) -> list[Step]:
        self.continue_option = self.READ_PRESSURE

        return [
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                pump_pwm=0,
            ),
            GetSensorReadings(
                number_readings=1,
                sensor=self.sensor,
                reading="pressure",
                on_reading=self.on_pressure_sensor_reading,
            ),
        ]

    def on_continue(self) -> Optional[list[Step]]:
        return self.continue_options[self.continue_option]() if not self.done else []

    def continue_read_pressure(self) -> list[Step]:
        elapsed_time = 0 if self._start_time is None else time.time() - self._start_time
        target_pwm = min(255, int((elapsed_time / 30) * 255))

        return [
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                pump_pwm=target_pwm,
            ),
            GetSensorReadings(
                sensor=self.sensor,
                reading="pressure",
                number_readings=1,
                on_reading=self.on_pressure_sensor_reading,
            ),
        ]

    def _on_ask_continue_result(self, answer: str):
        if answer.lower() in ["no", "n"]:
            self.logger.info("Manual overwrite")
            self.done = True
        elif answer.lower() in ["yes", "y"]:
            self._start_time = None
            self.continue_option = self.READ_PRESSURE

    def continue_ask_confirmation(self) -> list[Step]:
        """Ask user for confirmation.

        Returns:
            List[Step]: Steps to ask for confirmation
        """
        return [
            CSetRecordingSpeed(2000),
            CAskContinue(on_result=self._on_ask_continue_result),
            CSetRecordingSpeed(14),
        ]

    
    def on_pressure_sensor_reading(self, reading: np.ndarray):
        """Set the reading once received from the pressure sensor.

        Args:
            reading (float): Pressure sensor reading
        """

        reading = reading.tolist()
        reading = reading[0]

        if self._start_time is None:
            self._start_time = time.time()


        if time.time() - self._start_time >= 180:

            self.continue_option = self.ASK_CONFIRMATION
            return

        if self.readings:
            # Add new reading to list of existing readings
            self.readings.append(reading)
            self.logger.info(f"Sensor reading is {self.readings[-1]}.")

            # Still transferring
            if not self.discriminant(self.readings[-3:]):
                self.logger.info("Not trasnferred yet.")

            # Transfer detected
            else:
                self.logger.info("Transferred!")
                self.done = True

        # Set current readings to new reading
        else:
            self.readings = [reading]

        time.sleep(self.time_interval)

    def on_finish(self) -> list[Step]:
        return []


class WaitForEvaporation(ChemputerStep, AbstractDynamicStep):
    """Routine for evaporating solvent by applying vacuum in stages.
    The vacuum is increased in steps (Pressure Controlled) until full vacuum is reached.
    Completion is detected when pressure stabilizes or after a set time.
    """

    DEFAULT_PROPS = {}

    INTERNAL_PROPS = [
        "pneumatic_controller", 
        "pneumatic_controller_port",
        "trap",
        "waste_vessel",
    ]

    PROP_TYPES = {
        "pressure": float,
        "time": float,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
        "trap": str,
        "waste_vessel": str,
    }

    RAMP_RATE = 1000.0  # Pascals/s
    PRESSURE_TOLERANCE = 1000.0  # Pascals
    PLATEAU_THRESHOLD = 50.0  # Slope threshold
    BREAK_THRESHOLD = 100.0  # Slope threshold for break detection
    PWM_MIN = 0
    PWM_MAX = 255
    KP = 0.01  # Proportional gain
    KI = 0.00005  # Integral gain
    HOLD_DURATION = 30.0  # 30 seconds hold
    FINAL_STAGE_PWM_THRESHOLD = 30

    FINISH = 0
    READ_PRESSURE = 1

    def __init__(
        self,
        pressure: float,
        time: float,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        trap: str = None,
        waste_vessel: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())
        self.continue_options = {
            self.FINISH: lambda: [],
            self.READ_PRESSURE: self.continue_read_pressure,
        }
        self.reset()

    def reset(self):
        self.current_stage_idx = 0
        self.current_pwm = 0
        self.integral_term = 0.0
        self.current_pressure = None
        self.current_target_pressure = None
        self.stage_start_time = None
        self.process_start_time = None
        self.last_update_time = None
        self.stable_start_time = None
        self.readings = []
        self.boiling_start_time = None
        self.continue_option = self.READ_PRESSURE
        self.done = False

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        for node in graph.nodes:
            if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                self.pressure_sensor = node
                break

        if not self.pneumatic_controller:
            # This might fail if 'target' isn't set, but WaitForEvaporation usually
            # infers from context or is passed explicitly.
            pass

    def on_start(self) -> list[Step]:
        self.process_start_time = None
        self.stage_start_time = None
        self.last_update_time = None
        self.current_stage_idx = 0
        self.integral_term = 0.0
        self.current_pwm = 0
        self.stable_start_time = None
        self.boiling_start_time = None
        self.readings = []
        
        # Define stages: [40000, 30000, pressure] in pascals
        self.STAGES = [15000, 9000, self.pressure*100]
        
        # Calculate stage durations based on time split:
        # Stage 1: 1/5, Stage 2: 1/5, Stage 3: 3/5
        self.STAGE_DURATIONS = [
            self.time * 0.2,
            self.time * 0.2,
            self.time * 0.6
        ]
        
        self.logger.info(f"Starting Evaporation. Target Stages: {self.STAGES} with durations: {self.STAGE_DURATIONS}")
        self.continue_option = self.READ_PRESSURE

        return [
            GetSensorReadings(
                sensor=self.pressure_sensor,
                reading="pressure",
                number_readings=1,
                on_reading=self.on_pressure_sensor_reading,
            )
        ]

    def on_continue(self) -> Optional[list[Step]]:
        return self.continue_options[self.continue_option]() if not self.done else []

    def continue_read_pressure(self) -> list[Step]:
        # Wait for 1 second loop cycle roughly
        steps = [CWait(time=1.0)]

        if self.current_pressure is None:
            # Still waiting for first reading
            steps.append(
                GetSensorReadings(
                    sensor=self.pressure_sensor,
                    reading="pressure",
                    number_readings=1,
                    on_reading=self.on_pressure_sensor_reading,
                )
            )
            return steps

        now = time.time()

        if self.process_start_time is None:
            self.process_start_time = now
        if self.stage_start_time is None:
            self.stage_start_time = now
        if self.last_update_time is None:
            self.last_update_time = now
        
        # Initialize target pressure if needed
        if self.current_target_pressure is None:
            self.current_target_pressure = self.current_pressure
            self.last_update_time = now
            self.logger.info(
                f"Initializing target pressure to current pressure: {self.current_pressure:.2f} Pa"
            )

        # Determine if we are done with all stages
        if self.current_stage_idx >= len(self.STAGES):
            self.done = True
            return []

        target_stage_pressure = self.STAGES[self.current_stage_idx]
        current_stage_duration = self.STAGE_DURATIONS[self.current_stage_idx]
        
        # Time elapsed in current stage
        elapsed_stage_time = now - self.stage_start_time
        
        # Check if stage time is up
        is_time_up = elapsed_stage_time >= current_stage_duration

        # Calculate slope
        slope = 0.0
        is_flat = False
        if len(self.readings) >= 10:
            # Calculate slope over last 10 readings (approx 10s)
            y = self.readings[-10:]
            x = list(range(len(y)))
            slope = linregress(x, y)[0]
            self.logger.info(f"Current slope: {slope:.2f}")
            if abs(slope) < self.PLATEAU_THRESHOLD:
                is_flat = True
        
        # Plateau Check (Only at target pressure)
        is_at_target = abs(self.current_pressure - target_stage_pressure) <= self.PRESSURE_TOLERANCE
        is_plateau_at_target = is_flat and is_at_target

        # Stability Timer for Target Plateau
        if is_plateau_at_target:
            if self.stable_start_time is None:
                self.stable_start_time = now
        else:
            self.stable_start_time = None

        # Check held duration (Plateau for 1 min)
        held_duration = 0.0
        is_held_long_enough = False
        if self.stable_start_time is not None:
            held_duration = now - self.stable_start_time
            if held_duration >= self.HOLD_DURATION:
                is_held_long_enough = True

        should_transition = False
        is_last_stage = self.current_stage_idx == len(self.STAGES) - 1
        is_final_stage_break_ready = (
            is_last_stage
            and is_at_target
            and self.current_pwm <= self.FINAL_STAGE_PWM_THRESHOLD
        )
        
        if is_time_up:
            self.logger.info(f"Stage {self.current_stage_idx} time limit reached.")
            should_transition = True
        elif is_held_long_enough and self.current_pwm <= self.FINAL_STAGE_PWM_THRESHOLD:
            self.logger.info(f"Stage {self.current_stage_idx} plateau reached ({held_duration:.1f}s). Transitioning early.")
            should_transition = True
        elif is_last_stage and slope < -self.BREAK_THRESHOLD:
            if is_final_stage_break_ready:
                self.logger.info(
                    f"Evaporation break detected (Slope: {slope:.2f}, PWM: {self.current_pwm}, At Target: {is_at_target}). Solvent evaporated."
                )
                should_transition = True
            else:
                self.logger.info(
                    f"Final-stage break ignored (Slope: {slope:.2f}, PWM: {self.current_pwm}, PWM Threshold: {self.FINAL_STAGE_PWM_THRESHOLD}, At Target: {is_at_target})."
                )

        if should_transition:
            self.logger.info(
                f"Stage {self.STAGES[self.current_stage_idx]} pascals complete."
            )
            self.current_stage_idx += 1
            self.stage_start_time = now
            self.stable_start_time = None
            self.boiling_start_time = None
            self.readings = []  # Reset readings for new stage stability

            if self.current_stage_idx >= len(self.STAGES):
                self.done = True
                return steps
            
            # Update target pressure for next stage immediately if needed?
            # The next loop will handle ramp.

        # Control Logic (PI Controller for all stages)
        dt_raw = now - self.last_update_time
        dt = min(dt_raw, 2.0)
        self.last_update_time = now
        
        # Update target pressure (Ramp)
        diff = target_stage_pressure - self.current_target_pressure
        if abs(diff) > 100:
            change = self.RAMP_RATE * dt
            if abs(diff) < change:
                self.current_target_pressure = target_stage_pressure
            else:
                self.current_target_pressure += math.copysign(change, diff)

        # PWM Control Logic
        pressure_error = self.current_pressure - self.current_target_pressure

        # PI Control Logic
        # Proportional term
        proportional = self.KP * pressure_error

        # Integral term
        self.integral_term += self.KI * pressure_error * dt
        # Anti-windup for integral term
        self.integral_term = max(self.PWM_MIN, min(self.PWM_MAX, self.integral_term))

        # Calculate Output
        output_pwm = proportional + self.integral_term
        self.current_pwm = max(self.PWM_MIN, min(self.PWM_MAX, int(output_pwm)))

        steps.append(
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                pump_pwm=int(self.current_pwm),
            )
        )
        steps.append(
            GetSensorReadings(
                sensor=self.pressure_sensor,
                reading="pressure",
                number_readings=1,
                on_reading=self.on_pressure_sensor_reading,
            )
        )

        return steps

    def on_pressure_sensor_reading(self, reading: float):
        if hasattr(reading, "tolist"):
            reading = reading.tolist()
        if isinstance(reading, list):
            reading = reading[0]

        self.current_pressure = reading
        self.readings.append(reading)
        # Limit readings history
        if len(self.readings) > 20:
            self.readings.pop(0)

        self.logger.info(
            f"Pressure: {reading} pascals, Target: {self.current_target_pressure} pascals, PWM: {self.current_pwm}"
        )

    def on_finish(self) -> list[Step]:
        """Evaporation finished."""
        return [
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                pump_pwm=self.PWM_MAX,
            ),
            CWait(time=600.0),
        ]


class WaitForStabilization(ChemputerStep, AbstractDynamicStep):
    """Waits for pressure to stabilize in the cartrdige
    Args:
        pressure_sensor (str): Internal property. Node name of pressure
            sensor used in baristabot.
    """

    INTERNAL_PROPS = [
        "pressure_sensor",
    ]

    PROP_TYPES = {
        "pressure_sensor": str,
    }

    SLOPES = []  # Intialize slopes
    FINISH = 0  # Finish successfully
    READ_PRESSURE = 1  # Take pressure measurement

    def __init__(
        self,
        # Internal properties
        pressure_sensor: str = None,
        **kwargs,
    ) -> None:

        super().__init__(locals())

        self.continue_options = {
            self.FINISH: lambda: [],
            self.READ_PRESSURE: self.continue_read_pressure,
        }

        self.discriminant = self.default_discriminant()
        self.reset()

    def reset(self):
        """Reset all instance variables.

        Args:
        """

        # Thresholds for detecting transfer
        self.THRESHOLDS = [35, 1800]
        # Time (in seconds) for slope calculation
        self.TIMES = [1, 2, 3]
        self.readings = []
        self.slope_s3 = []
        self.continue_option = self.READ_PRESSURE
        self.done = False

    def default_discriminant(self, min_points=3) -> Callable[[Sequence[float]], bool]:
        """Factory method to return a customized discriminant function
        with the given properties.

        Args:
            min_points (int, optional): Minimum number of pressure
                measurement before detecting a trasnfer

        Returns:
            Callable: A (disciminant) function that takes a series of
                measurements and decides whether a phase change has occurred.
        """

        def discriminant(points: Sequence[float]) -> bool:
            """Discriminant function which analyses a series of readings
            from the pressure sensor for reading stabilization.

            Args:
                points (Sequence): All pressure measurements used

            Returns:
                bool: Whether phase change has occurred (True) or not (False).
            """

            # Collect at least the number of data points specified in
            # 'min_points' before making a judgement.
            if len(points) < min_points:
                return False

            # 1) Calculate the slope for the change of in the pressures. It uses
            # the laste 3 readings available. At this point all the masurements should
            # be every 1 s, so the times are fixed to [1,2,3] for simplicity.
            slope_3 = round(linregress(self.TIMES, points)[0])

            # 2) If it is passed the threshold then transfer is finished
            if -10 < slope_3 < 10:
                self.SLOPES.append(slope_3)
                if len(self.SLOPES) > 4:
                    return True
                else:
                    return False
            else:
                return False

        return discriminant

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        for node in graph.nodes:
            if graph.nodes[node]["class"] in PRESSURE_SENSOR_CLASSES:
                self.pressure_sensor = node
                break

    def on_start(self) -> list[Step]:
        """Initial pressure sensor reading.

        Returns:
            List[Step]: Pressure reading steps
        """

        self.continue_option = self.READ_PRESSURE

        return [
            GetSensorReadings(
                sensor=self.pressure_sensor,
                reading="pressure",
                number_readings=1,
                on_reading=self.on_pressure_sensor_reading,
            )
        ]

    def on_continue(self) -> Optional[list[Step]]:
        """Either finish or take pressure reading.

        Returns:
            Optional[List[Step]]: Read sensor if not
                                not finished, else []
        """

        return self.continue_options[self.continue_option]() if not self.done else []

    def continue_read_pressure(self) -> list[Step]:
        """Continue reading the pressure.

        Returns:
            List[Step]: Conductivity reading steps
        """

        self.continue_option = self.READ_PRESSURE

        return [
            GetSensorReadings(
                sensor=self.pressure_sensor,
                reading="pressure",
                number_readings=1,
                on_reading=self.on_pressure_sensor_reading,
            )
        ]

    def on_pressure_sensor_reading(self, reading: float):
        """Set the reading once received from the pressure sensor.

        Args:
            reading (float): COnductivity sensor reading
        """
        reading = reading.tolist()
        reading = reading[0]

        # Readings have been already been defined
        if self.readings:
            # Add new reading to list of existing readings
            self.readings.append(reading)
            self.logger.info(f"Sensor reading is {self.readings[-1]}.")

            # Still transferring
            if not self.discriminant(self.readings[-3:]):
                self.logger.info("Equilibrating.....")

            # Transfer detected
            else:
                self.logger.info("Pressure Stabilized")
                self.done = True

        # Set current readings to new reading
        else:
            self.readings = [reading]

        # Make sure to take a new reading
        time.sleep(2)

    def on_finish(self) -> list[Step]:
        """Pressure stabilized.

        Finish step
        """
        return []
