# External
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import VESSEL_PROP_TYPE
from xdl.steps import Step
from xdl.steps.templates import AbstractHeatChillStep
from xdl.utils.prop_limits import (
    HEATCHILL_PURPOSE_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
)

from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CSwitchPump, CSwitchVacuum, CWait
from baristabotxdl.steps.steps_utility import (
    HeatChillToTemp,
    StartStir,
    StopHeatChill,
    StopStir,
    Wait,
)

# Relative
from baristabotxdl.utils.execution import (
    get_pneumatic_controller,
    get_reactionware_tree,
)


class HeatChill(ChemputerStep, AbstractHeatChillStep):
    """Heat or chill cartridge to given temp for given time.

    Args:
        vessel (str): Vessel to heat/chill.
        temp (float): Temperature to heat/chill vessel to in °C.
        time (float): Time to heat/chill vessel for in seconds.
        stir (bool): True if step should be stirred, otherwise False.
        stir_speed (float): Speed to stir at in RPM. Only use if stir == True.
    """

    DEFAULT_PROPS = {
        # Mandatory
        "stir": True,
        "stir_speed": "500 RPM",
        "purpose": None,
        "pulse_time": "1 seconds",
        "sleep_time": "6 seconds",
        "pneumatic_controller": None,
        "pneumatic_controller_port": None,
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "time": float,
        "temp": float,
        "stir": bool,
        "stir_speed": float,
        "purpose": str,
        "vessel_type": str,
        "pulse": bool,
        "pulse_time": float,
        "sleep_time": float,
        "pneumatic_controller": list,
        "pneumatic_controller_port": list,
    }

    INTERNAL_PROPS = ["vessel_type", "pulse", "pulse_time", "sleep_time"]

    PROP_LIMITS = {
        "time": TIME_PROP_LIMIT,
        "temp": TEMP_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "purpose": HEATCHILL_PURPOSE_PROP_LIMIT,
    }

    WAIT_TIME_FOR_VACUUM = 1.5

    def __init__(
        self,
        # Mandatory
        vessel: VESSEL_PROP_TYPE,
        time: float,
        temp: float,
        stir: bool = "default",
        stir_speed: float = "default",
        purpose: str = "default",
        # Internal properties
        pulse: Optional[bool] = False,
        pulse_time: Optional[float] = "default",
        sleep_time: Optional[float] = "default",
        vessel_type: Optional[str] = None,
        pneumatic_controller: Optional[str] = "default",
        pneumatic_controller_port: Optional[str] = "default",
        **kwargs,
    ) -> None:

        # Initialize async_steps list
        self.async_local_steps = []
        self.vent = True
        self.reactionware_past = []
        self.reactionware_past_ports = []

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        (
            self.reactionware_past,
            self.reactionware_past_ports,
            _,
            _,
        ) = get_reactionware_tree(graph, vessel=self.vessel)

        # Obtain pneumatic controller if not defined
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
        if self.pneumatic_controller:
            steps = [
                CSwitchVacuum(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                ),
                CWait(time=self.WAIT_TIME_FOR_VACUUM),
            ]

            for port in self.reactionware_past_ports:
                steps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=port,
                    )
                )
            steps.append(
                CSwitchPump(pneumatic_controller=self.pneumatic_controller, on=False)
            )
        else:
            steps = []

        steps.append(
            # Heat or Chill the vessel
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=self.stir,
                stir_speed=self.stir_speed,
                pulses=False,
            )
        )

        # Turn off pump
        steps.extend(
            [
                # Wait for the required time
                Wait(time=self.time, vessel=self.vessel),
                # Stop Heating or chilling
                StopHeatChill(vessel=self.vessel),
            ]
        )

        # Insert a StartStir step at beginning if stirring required
        if self.stir:
            steps.insert(0, StartStir(vessel=self.vessel, stir_speed=self.stir_speed))

        # Add in a StopStir step at beginning if stirring not required
        else:
            steps.insert(0, StopStir(vessel=self.vessel))
        return steps

    def stop_async_steps(self) -> None:
        """Stops async steps once a step is done."""
        for async_step in self.async_local_steps:
            if hasattr(async_step.children[0], "done"):
                async_step.children[0].done = True

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get any requirements this step needs.

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            "vessel": {
                "heatchill": True,
                "temp": [self.temp],
            }
        }
