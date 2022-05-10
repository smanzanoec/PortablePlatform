from typing import List, Dict, Tuple, Any, Optional
from itertools import chain
from ...constants import (
    CHILLER_CLASSES,
    HEATER_CLASSES,
    STIRRER_CLASSES,
    VACUUM_CLASSES
)
from xdl.steps import AbstractStep, Step
from ..base_step import ChemputerStep
from ..steps_base import (
    CStopChiller,
    CStopHeat,
    CStopStir,
    CStopRecording
)

from xdl.utils.graph import undirected_neighbors

from .pneumatic_controller import StopCool
from .vacuum import StopVacuum

class Shutdown(ChemputerStep, AbstractStep):
    """XDL step to enact a Shutdown on the platform.
    Will iterate through all devices which can switch off.

    Inherits:
        AbstractStep, ChemputerStep
    """

    INTERNAL_PROPS = [
        'vacuums',
        'heaters',
        'stirrers',
        'chillers'
    ]

    PROP_TYPES = {
        'vacuums': List[str],
        'heaters': List[str],
        'stirrers': List[str],
        'chillers': List[str]
    }

    def __init__(
        self,
        # Internal properties
        vacuums: List[str] = [],
        heaters: List[str] = [],
        stirrers: List[str] = [],
        chillers: List[str] = [],
        **kwargs
    ) -> None:
        super().__init__(locals())

    def get_stirrer_steps(self) -> List[Step]:
        """Get steps to shutdown the stirrers

        Returns:
            List[Step]: Stirrer shutdown steps
        """

        return [
            CStopStir(stir)
            for stir in self.stirrers
        ]

    def get_heater_steps(self) -> List[Step]:
        """Get steps to shutdown the heaters

        Returns:
            List[Step]: HEater shutdown steps
        """

        return [
            CStopHeat(heat)
            for heat in self.heaters
        ]

    def get_chiller_steps(self) -> List[Step]:
        """Get the steps to shutdown the chillers

        Returns:
            List[Step]: Chiller shutdown steps
        """

        return [
            StopCool(chill)
            for chill in self.chillers
        ]
    
    def get_vacuum_steps(self) -> List[Step]:
        """Get the steps to shutdown the vacuums

        Returns:
            List[Step]: Vacuum shutdowen steps
        """

        return [
            StopVacuum(vac)
            for vac in self.vacuums
        ]
    
    def get_camera_steps(self) -> List[Step]:
        """Get the steps to shutdown the vacuums

        Returns:
            List[Step]: Vacuum shutdowen steps
        """

        return [CStopRecording()]

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """

        # Lists to hold hardware types
        chillers, stirrers, heaters, vacuums = [], [], [], []

        # Iterate through all nodes in the graph
        for node, data in graph.nodes(data=True):
            # Get all vessels attached to the current node
            vessel = [i for i in undirected_neighbors(graph, node)][0]

            # Chiller vessel
            if data["class"] in CHILLER_CLASSES:
                chillers.append(vessel)

            # Heater vessel
            if data["class"] in HEATER_CLASSES:
                heaters.append(vessel)

            # Stirrer vessel
            if data["class"] in STIRRER_CLASSES:
                stirrers.append(vessel)

            # Vacuum vessel
            if data["class"] in VACUUM_CLASSES:
                vacuums.append(vessel)


        # Set all hardware
        self.chillers = chillers
        self.heaters = heaters
        self.stirrers = stirrers
        self.vacuums = vacuums

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """

        return list(
            chain(
                self.get_stirrer_steps(),
                self.get_heater_steps(),
                self.get_chiller_steps(),
                self.get_vacuum_steps(),
                self.get_camera_steps(),
            )
        )
