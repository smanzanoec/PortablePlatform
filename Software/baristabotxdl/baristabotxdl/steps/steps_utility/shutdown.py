# External
from itertools import chain

from networkx import MultiDiGraph

# XDL
from xdl.steps import AbstractStep, Step

# Relative
from baristabotxdl.constants import (
    CHILLER_CLASSES,
    HEATER_CLASSES,
    STIRRER_CLASSES,
    VACUUM_CLASSES,
)
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import (
    CDisconnect,
    CResetChannels,
    CStirringControllerStop,
    CStopRecording,
    CStopSensors,
    CTemperatureControllerStop,
)
from baristabotxdl.steps.steps_utility.pneumatic_controller import StopCool


class Shutdown(ChemputerStep, AbstractStep):
    """XDL step to enact a Shutdown on the platform. Will iterate
    through all devices which can switch off.

    Inherits:
        AbstractStep, ChemputerStep
    """

    INTERNAL_PROPS = ["vacuums", "heaters", "stirrers", "chillers"]

    PROP_TYPES = {
        "vacuums": list[str],
        "heaters": list[str],
        "stirrers": list[str],
        "chillers": list[str],
    }

    def __init__(
        self,
        # Internal properties
        vacuums: list[str] = None,
        heaters: list[str] = None,
        stirrers: list[str] = None,
        chillers: list[str] = None,
        **kwargs,
    ) -> None:

        self.vacuums = vacuums if vacuums is not None else []
        self.heaters = heaters if heaters is not None else []
        self.stirrers = stirrers if stirrers is not None else []
        self.chillers = chillers if chillers is not None else []

        super().__init__(locals())

    def get_stirrer_steps(self) -> list[Step]:
        """Get steps to shutdown the stirrers.

        Returns:
            List[Step]: Stirrer shutdown steps
        """

        return [CStirringControllerStop(stir) for stir in self.stirrers]

    def get_heater_steps(self) -> list[Step]:
        """Get steps to shutdown the heaters.

        Returns:
            List[Step]: HEater shutdown steps
        """

        return [CTemperatureControllerStop(heat) for heat in self.heaters]

    def get_chiller_steps(self) -> list[Step]:
        """Get the steps to shutdown the chillers.

        Returns:
            List[Step]: Chiller shutdown steps
        """

        return [StopCool(chill) for chill in self.chillers]

    def get_vacuum_steps(self) -> list[Step]:
        """Get the steps to shutdown the vacuums.

        Returns:
            List[Step]: Vacuum shutdowen steps
        """

        return [CResetChannels(vacuum) for vacuum in self.vacuums]

    def get_camera_steps(self) -> list[Step]:
        """Get the steps to stop recording.

        Returns:
            List[Step]: Step to stop recording
        """

        return [CStopRecording()]

    def get_sensor_steps(self) -> list[Step]:
        """Get the steps to stop sensor threads.

        Returns:
            List[Step]: Stops sensors threads
        """

        return [CStopSensors()]

    def disconnect(self) -> list[Step]:
        """Disconnects from everything. This helps to stop the reading
        thread from sesnsors instead of just the writting file thread
        from stop_sensors.

        Returns:
            List[Step]: disconnects
        """

        return [CDisconnect()]

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

        # Lists to hold hardware types
        chillers, stirrers, heaters, vacuums = [], [], [], []

        # Iterate through all nodes in the graph
        for node, data in graph.nodes(data=True):

            # Chiller vessel
            if data["class"] in CHILLER_CLASSES:
                chillers.append(node)

            # Heater vessel
            if data["class"] in HEATER_CLASSES:
                heaters.append(node)

            # Stirrer vessel
            if data["class"] in STIRRER_CLASSES:
                stirrers.append(node)

            # Vacuum vessel
            if data["class"] in VACUUM_CLASSES:
                vacuums.append(node)

        # Set all hardware
        self.chillers = chillers
        self.heaters = heaters
        self.stirrers = stirrers
        self.vacuums = vacuums

    def get_steps(self) -> list[Step]:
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
                self.get_sensor_steps(),
                self.disconnect(),
            )
        )
