# External
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import VESSEL_PROP_TYPE
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractDryStep
from xdl.utils.prop_limits import PRESSURE_PROP_LIMIT, TEMP_PROP_LIMIT, TIME_PROP_LIMIT

# Relative
from baristabotxdl.constants import (
    CHEMPUTER_WASTE,
    DEFAULT_CANULA_FILTER_ASPIRATION,
    DEFAULT_DISPENSE_SPEED,
    DEFAULT_MOVE_SPEED,
)
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove
from baristabotxdl.steps.steps_utility import (
    HeatChillToTemp,
    StopStir,
    SwitchArgon,
    SwitchVacuum,
    Wait,
)
from baristabotxdl.steps.steps_utility.vacuum import ApplyVacuum
from baristabotxdl.utils.execution import (
    get_last_reactionware,
    get_nearest_node,
    get_pneumatic_controller,
    get_reactionware_tree,
    get_vessel_stirrer,
)
from baristabotxdl.utils.prop_limits import VESSEL_TYPE_PROP_LIMIT


class Dry(ChemputerStep, AbstractDryStep):
    """Dry given cartridge by applying vacuum for given time.

    Args:
        vessel (str): cartridge name to dry.
        time (float): Time to dry cartridge for in seconds. (optional)
        temp (float): Temperature to dry at.
        vessel_has_stirrer (bool): Given internally. True if vessel is connected
            to a stirrer.
        pneumatic_controller: (str): node name of pneumatic controller
    """

    DEFAULT_PROPS = {
        # Mandatory
        "time": "1 hr",
        "temp": None,
        "pressure": None,
        "continue_heatchill": False,
        "removes": "3",
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "time": float,
        "pressure": float,
        "temp": float,
        "continue_heatchill": bool,
        "waste_vessel": str,
        "vacuum": str,
        "vessel_type": str,
        "vessel_has_stirrer": bool,
        "last_cartridge": str,
        "pneumatic_controller": str,
        "removes": float,
        "foward_modules": list[str],
    }

    INTERNAL_PROPS = [
        "vacuum",
        "vessel_type",
        "vessel_has_stirrer",
        "last_cartridge",
        "pneumatic_controller",
        "removes",
    ]

    PROP_LIMITS = {
        # Mandatory
        "time": TIME_PROP_LIMIT,
        "temp": TEMP_PROP_LIMIT,
        "pressure": PRESSURE_PROP_LIMIT,
        "vessel_type": VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: str,
        time: Optional[float] = "default",
        pressure: Optional[float] = "default",
        temp: Optional[float] = "default",
        continue_heatchill: Optional[bool] = "default",
        # Internal properties
        removes: Optional[float] = "default",
        waste_vessel: Optional[str] = None,
        last_cartridge: str = None,
        vacuum: Optional[str] = None,
        vessel_type: Optional[str] = None,
        vessel_has_stirrer: Optional[bool] = True,
        pneumatic_controller: str = None,
        foward_modules: list[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def sanity_checks(self, graph: MultiDiGraph) -> list[Optional[Any]]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return []

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(graph, self.vessel, CHEMPUTER_WASTE)

        # Determine if the vessel has a stirrer attached
        if get_vessel_stirrer(graph, self.vessel):
            self.vessel_has_stirrer = True
        else:
            self.vessel_has_stirrer = False

        # Obtain the collector vessel if not defined
        if not self.last_cartridge:
            self.last_cartridge = get_last_reactionware(graph, self.vessel)

        # Get pneumatic controller to stop sensors
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

        # Get foward modules of the current vessel
        if not self.foward_modules:
            (
                _,
                _,
                self.foward_modules,
                self.ports_foward,
            ) = get_reactionware_tree(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if self.temp:
            return (
                self.get_empty_cartridge_steps()
                + self.get_start_heatchill_steps()
                + self.get_stop_stir_steps()
                + self.get_apply_vacuum_steps()
                + self.get_waste_steps()
            )
        else:
            return (
                self.get_empty_cartridge_steps()
                + self.get_stop_stir_steps()
                + self.get_apply_vacuum_steps()
                + self.get_waste_steps()
            )

    def get_start_heatchill_steps(self) -> list[Optional[Step]]:
        """Get HeatChill steps required.

        Returns:
            List[Optional[Step]]: HeatChill steps if needed, else []
        """

        # Get HeatChill step if a temperature is defined, else []
        return (
            [HeatChillToTemp(vessel=self.vessel, temp=self.temp, stir=True)]
            if self.temp is not None
            else []
        )

    def get_stop_stir_steps(self) -> list[Optional[Step]]:
        """Get steps associated with stopping attached stirrers.

        Returns:
            List[Optional[Step]]: StopStir steps if the vessel has a stirrer,
                                else []
        """

        # Return StopStir if the vessel has a stirrer attached, else []
        return [StopStir(vessel=self.vessel)] if self.vessel_has_stirrer else []

    def get_apply_vacuum_steps(self) -> list[Step]:
        """Get steps associated with applying a vacuum for a specific
        time for drying the cartrdige. This depends on which cartrdige
        is going to be dried.

        Returns:
            List[Step]: ApplyVacuum steps.
        """

        substeps = []

        if not self.foward_modules:
            return [ApplyVacuum(vessel=self.vessel, time=self.time)]

        if self.vessel in self.foward_modules:
            self.foward_modules.remove(self.vessel)

        for module in self.foward_modules:
            substeps.append(SwitchVacuum(module))

        substeps.append(Wait(time=self.time))

        for module in reversed(self.foward_modules):
            substeps.append(SwitchArgon(module))

        return substeps

    def get_empty_cartridge_steps(self) -> list[Step]:
        """Get steps associated with emptying the last cartrdige before
        applying a vacuum. This is to protect the sensor from chemical
        vapors.

        Returns:
            List[Step]: CMove steps.
        """
        if not self.removes:
            return []

        else:
            return [
                CMove(
                    from_vessel=self.last_cartridge,
                    to_vessel=self.waste_vessel,
                    aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                    move_speed=DEFAULT_MOVE_SPEED,
                    dispense_speed=DEFAULT_DISPENSE_SPEED,
                    volume="all",  # FIXME Tracking volume
                )
            ]

    def get_waste_steps(self) -> list[Step]:
        """Get steps associated emptying last cartrdige from residual
        solvent after drying.

        Returns:
            List[Step]: CMove steps.
        """
        if not self.removes:
            return []

        else:
            return [
                CMove(
                    from_vessel=self.last_cartridge,
                    to_vessel=self.waste_vessel,
                    volume="all",
                )  # FIXME Tracking volume
            ]

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get any requirements this step needs.

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            "vessel": {
                "temp": [item for item in [self.temp] if item is not None],
            }
        }
