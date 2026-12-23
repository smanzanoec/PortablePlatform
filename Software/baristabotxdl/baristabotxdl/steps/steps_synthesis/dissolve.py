# External
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractDissolveStep
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

# Relative
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_synthesis.add import Add
from baristabotxdl.steps.steps_utility import HeatChillToTemp, Stir, StopHeatChill, Wait


class Dissolve(ChemputerStep, AbstractDissolveStep):
    """Dissolve contents of cartridge with given solvent.

    Args:
        vessel (str): cartridge to dissolve contents in.
        solvent (str): Solvent to dissolve contents of cartridge with.
        volume (float): Volume of solvent to use.
        temp (float): Temperature to stir at. Optional.
        time (float): Time to stir for. Optional.
        stir_speed (float): Speed to stir at in RPM.
        solvent_vessel (str): Given internally. Flask containing solvent.
        vessel_type (str): Given internally. 'reactor', 'filter', 'rotavap',
            'flask' or 'separator'.
    """

    DEFAULT_PROPS = {
        # Mandatory
        "time": "20 minutes",
        "temp": "25°C",
        "stir_speed": None,
        "volume": None,
        "amount": None,
        "settling_time": None,
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "solvent": REAGENT_PROP_TYPE,
        "volume": float,
        "temp": float,
        "time": float,
        "stir_speed": float,
        "amount": str,
        "settling_time": float,
    }

    INTERNAL_PROPS = []

    PROP_LIMITS = {
        # Mandatory
        "volume": VOLUME_PROP_LIMIT,
        "temp": TEMP_PROP_LIMIT,
        "time": TIME_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "settling_time": TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: str,
        solvent: str,
        volume: float,
        temp: Optional[float] = "default",
        time: Optional[float] = "default",
        stir_speed: Optional[float] = "default",
        amount: Optional[str] = "default",
        settling_time: Optional[float] = "default",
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
        if self.temp <= 25:
            steps = [
                Add(
                    reagent=self.solvent,
                    volume=self.volume,
                    vessel=self.vessel,
                    stir=True,
                    stir_speed=self.stir_speed,
                ),
                Stir(
                    vessel=self.vessel,
                    time=self.time,
                    stir_speed=self.stir_speed,
                ),
            ]
            if self.settling_time:
                steps.append(Wait(time=self.settling_time))
            return steps

        else:
            steps = [
                Add(
                    reagent=self.solvent,
                    volume=self.volume,
                    vessel=self.vessel,
                    stir=True,
                    stir_speed=self.stir_speed,
                ),
                HeatChillToTemp(
                    vessel=self.vessel,
                    temp=self.temp,
                    stir=True,
                    stir_speed=self.stir_speed,
                ),
                Wait(time=self.time),
                StopHeatChill(vessel=self.vessel),
            ]

            if self.settling_time:
                steps.append(Wait(time=self.settling_time))

            return steps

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
                "stir": True,
            }
        }

    def scale(self, scale: float):
        """Scale volumes and/or masses by a given factor.

        Args:
            scale (float): Scaling factor
        """
        self.scale *= scale
