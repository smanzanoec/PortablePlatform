# External
from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.steps.base_steps import AbstractStep, Step
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import PRESSURE_PROP_LIMIT, TIME_PROP_LIMIT

from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CResetChannels, CStopVacuum
from baristabotxdl.steps.steps_utility.general import Wait
from baristabotxdl.steps.steps_utility.pneumatic_controller import (
    SwitchArgon,
    SwitchVacuum,
)

# Relative
from baristabotxdl.utils.execution import get_pneumatic_controller
from baristabotxdl.utils.prop_limits import PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT


class StartVacuum(ChemputerStep, AbstractStep):
    """Start vacuum pump attached to given vessel.

    Args:
        vessel (str): Vessel name to start vacuum on.
    """

    DEFAULT_PROPS = {}

    PROP_TYPES = {
        "vessel": str,
    }

    PROP_LIMITS = {}

    def __init__(self, vessel: str, **kwargs) -> None:
        super().__init__(locals())

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [SwitchVacuum(vessel=self.vessel)]


class StopVacuum(ChemputerStep, AbstractStep):
    """Stop vacuum pump attached to given vessel.

    Args:
        vessel (str): Vessel name to stop vacuum on.
    """

    INTERNAL_PROPS = [
        "pneumatic_controller",
    ]

    PROP_TYPES = {
        "port": int,
        "vessel": str,
        "pneumatic_controller": str,
    }

    PROP_LIMITS = {
        "port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: Optional[int] = None,
        pneumatic_controller: Optional[str] = None,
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
            self.pneumatic_controller, self.port = get_pneumatic_controller(
                graph, self.vessel
            )

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CStopVacuum(port=self.port, pneumatic_controller=self.pneumatic_controller)
        ]


class ApplyVacuum(ChemputerStep, AbstractStep):
    """Apply vacuum to given vessel for given amount of time.

    Assumes one of following hardware setups:     pneumatic_controller
    <-> vessel
    """

    DEFAULT_PROPS = {"pressure": None}

    INTERNAL_PROPS = ["pneumatic_controller"]

    PROP_TYPES = {
        "vessel": str,
        "time": float,
        "vessel_type": str,
        "sleep_sensors": bool,
        "pneumatic_controller": str,
        "pressure": float,
    }

    PROP_LIMITS = {
        "time": TIME_PROP_LIMIT,
        "pressure": PRESSURE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float,
        sleep_sensors: bool = True,
        # Internal properties
        vessel_type: str = None,
        pneumatic_controller: str = None,
        pressure: Optional[float] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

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
            ),
            SanityCheck(
                condition=(self.pneumatic_controller),
                error_msg="Neither of valid hardware setups found.\n\
                    Option 1: vessel <-> pneumatic controller\n\
                        Option 2: vessel <-> valve -> vacuum <- \
                            (Optional vacuum device)",
            ),
            SanityCheck(
                condition=(self.pneumatic_controller),
                error_msg="Using vacuum valve, but cannot find inert gas or an unused\
                    port to connect to after applying vacuum.",
            ),
            SanityCheck(
                condition=self.time > 0,
                error_msg="time property must be > 0",
            ),
        ]

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            SwitchVacuum(self.vessel),
            Wait(
                time=self.time,
                vessel=self.vessel,
                sleep_sensors=self.sleep_sensors,
            ),
            SwitchArgon(self.vessel),
        ]


class ResetVacuum(ChemputerStep, AbstractStep):
    """Resets vacuum in Pneumatic Controller.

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
    ]

    PROP_TYPES = {
        "pneumatic_controller": str,
    }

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
        return [CResetChannels(pneumatic_controller=self.pneumatic_controller)]
