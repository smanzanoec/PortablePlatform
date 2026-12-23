from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import VESSEL_PROP_TYPE
from xdl.steps.base_steps import Step
from xdl.steps.templates import (
    AbstractPurgeStep,
    AbstractStartPurgeStep,
    AbstractStopPurgeStep,
)
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import PRESSURE_PROP_LIMIT, TIME_PROP_LIMIT

from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CResetChannels, CSwitchPump
from baristabotxdl.steps.steps_utility import SwitchVacuum
from baristabotxdl.steps.steps_utility.general import Wait

# Relative
from baristabotxdl.utils.execution import (
    get_pneumatic_controller,
    get_reactionware_tree,
    node_in_graph,
)


class StartPurge(ChemputerStep, AbstractStartPurgeStep):

    DEFAULT_PROPS = {
        "gas": None,
        "pressure": None,
        "flow_rate": None,
    }

    INTERNAL_PROPS = []

    PROP_TYPES = {
        "vessel": VESSEL_PROP_TYPE,
        "pressure": float,
        "flow_rate": float,
        "gas": str,
        "pneumatic_controller": str,
    }

    PROP_LIMITS = {
        "pressure": PRESSURE_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: VESSEL_PROP_TYPE,
        pressure: Optional[float] = "default",
        flow_rate: Optional[float] = "default",
        gas: Optional[float] = "default",
        # Internal properties
        pneumatic_controller: Optional[float] = None,
        **kwargs,
    ):

        self.reactionware_past = []

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        (
            self.reactionware_past,
            _,
            _,
            _,
        ) = get_reactionware_tree(graph, vessel=self.vessel)

        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            self.pneumatic_controller, _ = get_pneumatic_controller(graph, self.vessel)

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.vessel in graph.nodes(),
                error_msg=f"vessel {self.vessel} not found in graph.",
            )
        ]

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []

        for cartridge in self.reactionware_past:
            steps.append(SwitchVacuum(vessel=cartridge))
        # Tunr off pump
        steps.extend(
            [
                CSwitchPump(pneumatic_controller=self.pneumatic_controller, on=False),
            ]
        )

        return steps


class StopPurge(ChemputerStep, AbstractStopPurgeStep):

    INTERNAL_PROPS = []

    PROP_TYPES = {
        "vessel": VESSEL_PROP_TYPE,
        "last_cartridge": str,
        "pneumatic_controller": str,
    }

    PROP_LIMITS = {}

    def __init__(
        self,
        vessel: str,
        # Internal properties
        last_cartridge: str = None,
        pneumatic_controller: str = None,
        **kwargs,
    ):
        super().__init__(locals())

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.vessel in graph.nodes(),
                error_msg=f"vessel {self.vessel} not found in graph.",
            )
        ]

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            self.pneumatic_controller, _ = get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CResetChannels(self.pneumatic_controller)]


class Purge(ChemputerStep, AbstractPurgeStep):

    DEFAULT_PROPS = {
        "time": "1 min",
        "gas": None,
        "pressure": None,
        "flow_rate": None,
    }

    PROP_TYPES = {
        "vessel": VESSEL_PROP_TYPE,
        "time": float,
        "gas": str,
        "pressure": float,
        "flow_rate": float,
    }

    PROP_LIMITS = {"time": TIME_PROP_LIMIT, "pressure": PRESSURE_PROP_LIMIT}

    def __init__(
        self,
        vessel: str,
        time: float = "default",
        gas: Optional[str] = "default",
        pressure: Optional[float] = "default",
        flow_rate: Optional[float] = "default",
        **kwargs,
    ):
        super().__init__(locals())

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=node_in_graph(graph, self.vessel),
                error_msg=f"Unable to find {self.vessel} in graph.",
            ),
            SanityCheck(condition=self.time > 0, error_msg="Purge time must be > 0."),
        ]

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        return

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            StartPurge(vessel=self.vessel),
            Wait(time=self.time, vessel=self.vessel),
            StopPurge(vessel=self.vessel),
        ]
