from typing import Optional, List, Dict, Any
from xdl.steps.base_steps import Step, AbstractStep
from ..base_step import ChemputerStep
from ..steps_utility import (
    StopStir, StartStir, Transfer,)
from ...constants import (
    DEFAULT_FILTER_ANTICLOGGING_ASPIRATION_SPEED,
)
from xdl.utils.misc import SanityCheck
from ...utils.execution import get_reactionware_path, get_trap_waste
from xdl.utils.prop_limits import (
    VOLUME_PROP_LIMIT,
    TIME_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT
)
from ...utils.execution import get_nearest_node
from ...constants import CHEMPUTER_WASTE
from ..steps_base import CMove


class Filter(ChemputerStep, AbstractStep):
    """Filter contents of filter cartrdige. Apply vacuum to the neighbor cartrdige to
    move the contents to the collector
    
    Args:
        filter_vessel (str): Filter cartridge.
        path (list): Path for contents to reach the collector cartridge
    """

    DEFAULT_PROPS = {
        'volume':'12.5',
        'removes': '3',
        'stir': False
    }
    
    PROP_TYPES = {
        'volume': str,
        'removes': str,
        'filter_vessel': str,
        'path': List[str],
        'collector': str,
        'waste_vessel': str,
        'time': str,
        'stir': bool
    }
    INTERNAL_PROPS = [
        'filter_vessel',
        'path',
        'collector',
        'waste_vessel',
        'volume',
        'removes',
        'time',
        'stir'
    ]

    def __init__(
        self,
        filter_vessel: str,
        
        # Internal properties
        path: List[str] = None,
        collector: str = None,
        waste_vessel: Optional[str] = None,
        volume: Optional[str] = 'default',
        removes: Optional[str] = 'default',
        stir: Optional[bool] = 'default',
        time: Optional[str] = None,
         **kwargs,
    ) -> None:
        super().__init__(locals())
    
    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        # Obtain path for contents to reach the collector
        if not self.path:
            self.path, _ = get_reactionware_path(graph, self.filter_vessel)

        # Obtain the collector vessel if not defined
        if not self.collector:
            _, self.collector = get_trap_waste(graph)

        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self.filter_vessel, CHEMPUTER_WASTE)
    
    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if self.path:
            steps = [StopStir(
                vessel=self.filter_vessel)]
            for item in self.path[:-1]:
                steps.append(
                    Transfer(
                        from_vessel = item,
                        to_vessel = self.path[self.path.index(item)+1],
                        time=self.time,
                        stir=self.stir)
                    )
            
            # Not removing waste from the system 
            # for analysis
            if not self.removes:
                return steps
            
            # Empty collector module
            else:
                steps.extend([
                    CMove(
                        from_vessel=self.collector,
                        to_vessel=self.waste_vessel,
                        aspiration_speed=60,
                        move_speed=60,
                        dispense_speed=60,
                        volume=self.volume,
                        repeats=self.removes)
                ])
                return steps
        else:
            return []

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        full_node = graph.nodes[self.filter_vessel]
        return [
            SanityCheck(
                condition='can_filter' in full_node and full_node['can_filter'],
                error_msg=f"from_vessel ({self.filter_vessel}) doesn't have\
 can_filter property == True"
            )
        ]

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get the requirements needed for this step

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {
            'filter_vessel': {
                'filter': True
            }
        }

