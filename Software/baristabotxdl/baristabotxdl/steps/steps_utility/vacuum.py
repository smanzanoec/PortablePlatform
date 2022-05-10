from typing import List, Dict, Optional
from xdl.steps.base_steps import Step, AbstractStep
from ..base_step import ChemputerStep
from ..steps_base import (
    CStartVacuum,
    CStopVacuum,
    CConnect,
    CValveMoveToPosition,
)
from .pneumatic_controller import SwitchArgon, SwitchVacuum
from .general import Wait
from ...utils.execution import (
    get_pneumatic_controller,
    get_vessel_type,
)
from xdl.utils.misc import SanityCheck
from xdl.utils.graph import undirected_neighbors
from xdl.utils.prop_limits import PRESSURE_PROP_LIMIT, TIME_PROP_LIMIT
from ...utils.prop_limits import (
    VESSEL_TYPE_PROP_LIMIT,
    VALVE_PORT_PROP_LIMIT,
    PORT_PROP_LIMIT,
    PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT
)

class StartVacuum(ChemputerStep, AbstractStep):
    """Start vacuum pump attached to given vessel.

    Args:
        vessel (str): Vessel name to start vacuum on.
    """

    DEFAULT_PROPS = {
    }

    PROP_TYPES = {
        'vessel': str,
    }

    PROP_LIMITS = {
    }

    def __init__(
        self,
        vessel: str,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            SwitchVacuum(vessel=self.vessel)
        ]

class StopVacuum(ChemputerStep, AbstractStep):
    """Stop vacuum pump attached to given vessel.

    Args:
        vessel (str): Vessel name to stop vacuum on.
    """

    INTERNAL_PROPS = [
        'pneumatic_controller',
    ]

    PROP_TYPES = {
        'port': int,
        'vessel': str,
        'pneumatic_controller': str,
    }

    PROP_LIMITS = {
        'port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: Optional[int] = None,
        pneumatic_controller: Optional[str] = None, 
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.port =\
                get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CStopVacuum(
            port=self.port,
            pneumatic_controller = self.pneumatic_controller)]

class ApplyVacuum(ChemputerStep, AbstractStep):
    """Apply vacuum to given vessel for given amount of time.
    Assumes one of following hardware setups:
        pneumatic_controller <-> vessel
    """

    DEFAULT_PROPS = {
    }

    INTERNAL_PROPS = [
        'pneumatic_controller'
    ]

    PROP_TYPES = {
        'vessel': str,
        'time': float,
        'port': str,
        'vessel_type': str,
        'pneumatic_controller': str
    }

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
        'port': PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float,
        port: str = None,

        # Internal properties
        vessel_type: str = None,
        pneumatic_controller: str = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """

        self.pneumatic_controller, _ = get_pneumatic_controller(graph, self.vessel)

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.vessel in graph.nodes(),
                error_msg=f'vessel {self.vessel} not found in graph.',
            ),
            SanityCheck(
                condition=(
                    self.pneumatic_controller
                ),
                error_msg=f'Neither of valid hardware setups found.\n\
 Option 1: vessel <-> pneumatic controller\n\
 Option 2: vessel <-> valve -> vacuum <- (Optional vacuum device)',
            ),
            SanityCheck(
                condition=(
                    self.pneumatic_controller
                ),
                error_msg=f'Using vacuum valve, but cannot find inert gas or an unused\
 port to connect to after applying vacuum.',
            ),
            SanityCheck(
                condition=self.time > 0,
                error_msg=f'time property must be > 0',
            ),
        ]

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            SwitchVacuum(self.vessel),
            Wait(time=self.time,vessel=self.vessel),
            SwitchArgon(self.vessel),
        ]
