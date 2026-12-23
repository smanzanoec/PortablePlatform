# External
from typing import Any, Optional, Union

from networkx import MultiDiGraph

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractWashSolidStep
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
    WASH_SOLID_STIR_PROP_LIMIT,
)

# Relative
from baristabotxdl.constants import CHEMPUTER_WASTE
from baristabotxdl.localisation import HUMAN_READABLE_STEPS
from baristabotxdl.steps.steps_base import ChemputerStep
from baristabotxdl.steps.steps_synthesis import Filter
from baristabotxdl.steps.steps_synthesis.add import Add
from baristabotxdl.steps.steps_utility import Stir
from baristabotxdl.utils.execution import get_nearest_node, get_vessel_type
from baristabotxdl.utils.prop_limits import VESSEL_TYPE_PROP_LIMIT


class WashSolid(ChemputerStep, AbstractWashSolidStep):
    """Wash filter cake with given volume of given solvent.

    Args:
        vessel (str): Vessel containing contents to wash.
        solvent (str): Solvent to wash with.
        volume (float): Volume of solvent to wash with.
        temp (float): Optional. Temperature to perform wash at.
        stir (Union[float, str]): True, 'solvent' or False. True means stir from
            the start until the solvent has been removed. 'solvent' means stir
            after the solvent has been added and stop before it is removed.
            False means don't stir.
        time (float): Time to stir for after solvent has been added. Only
            relevant if stir is True or 'solvent'.
        stir_speed (float): Speed to stir at in RPM. Only relevant if stir is
            True or 'solvent'.
        waste_vessel (str): Given internally. Vessel to send waste to.
        vessel_type (str): Given internally. 'reactor', 'filter', 'rotavap',
            'flask' or 'separator'.
    """

    DEFAULT_PROPS = {
        # Mandatory
        "filtrate_vessel": None,
        "temp": None,
        "stir": True,
        "stir_speed": "500 RPM",
        "time": "30 seconds",
        "repeats": 1,
        "volume": "20 mL",
        "anticlogging": False,
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "solvent": REAGENT_PROP_TYPE,
        "volume": float,
        "filtrate_vessel": VESSEL_PROP_TYPE,
        "temp": float,
        "stir": Union[str, bool],
        "stir_speed": float,
        "time": float,
        "repeats": int,
        "anticlogging": bool,
        "waste_vessel": str,
        "vessel_type": str,
    }

    INTERNAL_PROPS = [
        "waste_vessel",
        "vessel_type",
    ]

    ALWAYS_WRITE = [
        "volume",
    ]

    PROP_LIMITS = {
        # Mandatory
        "temp": TEMP_PROP_LIMIT,
        "stir": WASH_SOLID_STIR_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "time": TIME_PROP_LIMIT,
        "volume": VOLUME_PROP_LIMIT,
        "vessel_type": VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: str,
        solvent: str,
        volume: Optional[float] = "default",
        filtrate_vessel: Optional[str] = "default",
        temp: Optional[float] = None,
        stir: Optional[Union[bool, str]] = "default",
        stir_speed: Optional[float] = "default",
        time: Optional[float] = "default",
        repeats: Optional[int] = "default",
        # Internal properties
        anticlogging: Optional[bool] = "default",
        collector: str = None,
        waste_vessel: Optional[str] = None,
        vessel_type: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(graph, self.vessel, CHEMPUTER_WASTE)

        if not self.vessel_type:
            self.vessel_type = get_vessel_type(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []

        # Set up repeats range
        n_repeats = range(self.repeats)

        # If it is the first wash, prime tubings, else don't prime
        for wash in n_repeats:
            if wash == n_repeats[0]:
                steps.extend(
                    [
                        Add(
                            vessel=self.vessel,
                            reagent=self.solvent,
                            volume=self.volume,
                        ),
                        Stir(
                            vessel=self.vessel,
                            time=self.time,
                            stir_speed=self.stir_speed,
                        ),
                        Filter(vessel=self.vessel, stir="False", clean="False"),
                    ]
                )
            else:
                steps.extend(
                    [
                        Add(
                            vessel=self.vessel,
                            reagent=self.solvent,
                            volume=self.volume,
                            prime=False,
                        ),
                        Stir(
                            vessel=self.vessel,
                            time=self.time,
                            stir_speed=self.stir_speed,
                        ),
                        Filter(vessel=self.vessel, stir="False", clean="False"),
                    ]
                )

        return steps

    def human_readable(self, language="en"):
        """Show repeats in solvent volume like 'ethanol (3 × 50 mL)'."""

        # English uses new conditional human readable template system
        if language == "en":
            return super().human_readable(language=language)

        # Non english languages use old human readable template system
        props = self.formatted_properties()
        if "repeat" in props and int(self.repeat) > 1:
            props["volume"] = f"{self.repeat} × {props['volume']}"
        try:
            return HUMAN_READABLE_STEPS["WashSolid"][language].format(**props)
        except KeyError:
            return self.name

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get any requirements this step needs.

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            "vessel": {
                "stir": self.stir is False,
            }
        }

    def scale(self, scale: float):
        """Scale volumes and/or masses by a given factor.

        Args:
            scale (float): Scaling factor
        """
        self.volume *= scale
