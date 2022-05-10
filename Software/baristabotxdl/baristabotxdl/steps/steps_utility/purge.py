from typing import Optional, List, Dict, Any, Tuple
from ..steps_utility.pneumatic_controller import SwitchArgon, SwitchVacuum
from .general import Wait
from xdl.steps.base_steps import AbstractStep, Step
from ..base_step import ChemputerStep
from xdl.utils.misc import SanityCheck
from ...utils.execution import (
    get_pneumatic_controller, node_in_graph, get_last_reactionware
)
from ...utils.prop_limits import VALVE_PORT_PROP_LIMIT
from xdl.utils.prop_limits import TIME_PROP_LIMIT

class StartPurge(ChemputerStep, AbstractStep):

    INTERNAL_PROPS = [
        'pneumatic_controller',
    ]

    PROP_TYPES = {
        'vessel': str,
        'pneumatic_controller': str,
        'last_vessel': str,
    }

    def __init__(
        self,
        vessel: str,

        # Internal properties
        pneumatic_controller: str = None,
        last_vessel:str = None,
        **kwargs,
    ):
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)
        
        self.last_vessel = get_last_reactionware(graph, self.vessel)
        
    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.pneumatic_controller,
                error_msg=f'Cannot find pneumatic controller connected to\
 {self.vessel} so cannot purge.'
            )
        ]

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            SwitchVacuum(
                vessel=self.last_vessel,
            ),
        ]
class StopPurge(ChemputerStep, AbstractStep):

    INTERNAL_PROPS = [
        'pneumatic_controller',
    ]

    PROP_TYPES = {
        'vessel': str,
        'pneumatic_controller': str,
        'last_vessel': str,
    }

    PROP_LIMITS = {
    }

    def __init__(
        self,
        vessel: str,

        # Internal properties
        pneumatic_controller: str = None,
        last_vessel:str = None,
        **kwargs
    ):
        super().__init__(locals())

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.pneumatic_controller,
                error_msg=f'Cannot find pneumatic controller connected to\
 {self.vessel} so cannot purge.'
            ),

            SanityCheck(
                condition=node_in_graph(graph, self.vessel),
                error_msg=f'Unable to find {self.vessel} in graph.'
            )
        ]

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)
        
        self.last_vessel = get_last_reactionware(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            SwitchArgon(
                vessel=self.last_vessel,
                after_switch_wait='default',
            )
        ]
class Purge(ChemputerStep, AbstractStep):

    DEFAULT_PROPS = {
        'time': '1 minutes',
        'cycles': '3'
    }

    PROP_TYPES = {
        'vessel': str,
        'time': float,
        'cycles': int,
    }

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float = 'default',
        cycles: Optional[int] = 'default',
        **kwargs,
    ):
        super().__init__(locals())

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=node_in_graph(graph, self.vessel),
                error_msg=f'Unable to find {self.vessel} in graph.',
            ),
            SanityCheck(
                condition=self.time > 0,
                error_msg='Purge time must be > 0.'
            )
        ]

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        return

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []
        for _ in range(self.cycles):
            steps.extend([
                StartPurge(vessel=self.vessel),
                Wait(time=self.time, vessel=self.vessel),
                StopPurge(vessel=self.vessel)
            ])
        return steps
