# External
from typing import Any, Optional

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractPrecipitateStep
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

# Relative
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_synthesis.add import Add
from baristabotxdl.steps.steps_utility import HeatChillToTemp, Stir


class Precipitate(ChemputerStep, AbstractPrecipitateStep):
    """Step to cause precipitation by changing temperature and stirring
    for some time.

    Args:
        vessel (str): Cartridge to trigger precipitation in.
        temp (float): Optional. Temperature to chill to to cause precipitation.
            If not given room temperature is used.
        time (float): Optional.  Time to stir the cartridge for after temp is reached.
    """

    DEFAULT_PROPS = {
        # Mandatory
        "temp": "25°C",
        "time": "60 mins",
        "stir_speed": "500 RPM",
        "reagent": None,
        "volume": None,
        "amount": None,
        "add_time": None,
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "temp": float,
        "time": float,
        "stir_speed": float,
        "reagent": REAGENT_PROP_TYPE,
        "volume": float,
        "amount": str,
        "add_time": float,
    }

    PROP_LIMITS = {
        # Mandatory
        "temp": TEMP_PROP_LIMIT,
        "time": TIME_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "volume": VOLUME_PROP_LIMIT,
        "add_time": TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: str,
        temp: Optional[float] = "default",
        time: Optional[float] = "default",
        reagent: Optional[float] = "default",
        volume: Optional[float] = "default",
        amount: Optional[str] = "default",
        add_time: Optional[float] = "default",
        stir_speed: Optional[float] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """

        return self.get_reagent_addition_steps() + self.get_heat_and_stir_steps()

    def get_heat_and_stir_steps(self):
        return [
            HeatChillToTemp(vessel=self.vessel, temp=self.temp, stir=True),
            Stir(vessel=self.vessel, time=self.time, stir_speed=self.stir_speed),
        ]

    def get_reagent_addition_steps(self):
        if self.reagent is not None:
            return [
                Add(
                    reagent=self.reagent,
                    vessel=self.vessel,
                    volume=self.volume,
                    amount=self.amount,
                    time=self.add_time,
                )
            ]

        return []

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get the requirements needed for this step.

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {"vessel": {"temp": [self.temp]}}
