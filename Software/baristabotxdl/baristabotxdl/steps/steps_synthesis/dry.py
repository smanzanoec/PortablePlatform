from baristabotxdl.steps.steps_utility.general import Wait
from typing import Optional, List, Dict, Any, Union
from networkx import MultiDiGraph

# XDL
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractDryStep
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    PRESSURE_PROP_LIMIT
)
from xdl.constants import VESSEL_PROP_TYPE

# Relative
from ..base_step import ChemputerStep
from ..steps_utility.vacuum import ApplyVacuum
from ..steps_utility import (
    StopStir,
    HeatChillToTemp,
    StopMonitorPressure,
    RestartMonitorPressure,
    SwitchVacuum,
    SwitchArgon
)
from ..steps_base import CMove
from ...constants import (
    CHEMPUTER_WASTE,
)
from xdl.constants import ROOM_TEMPERATURE
from ...utils.execution import (
    get_nearest_node,
    get_reactionware_tree,
    get_vessel_stirrer,
    get_trap_waste,
    get_pneumatic_controller,
    get_reactionware_tree
)
from ...utils.prop_limits import VALVE_PORT_PROP_LIMIT, VESSEL_TYPE_PROP_LIMIT

class Dry(ChemputerStep, AbstractDryStep):
    """Dry given cartridge by applying vacuum for given time.

    Args:
        vessel (str): cartridge name to dry.
        time (float): Time to dry cartridge for in seconds. (optional)
        temp (float): Temperature to dry at.
        vessel_has_stirrer (bool): Given internally. True if vessel is connected
            to a stirrer.
        pneumatic_controller: (str): Internal property, node name of pneumatic controller
    """

    DEFAULT_PROPS = {
        'time': '1 hr',
        'continue_heatchill': False,
        'removes': '3',
        'temp': None,
        'pressure': None,
    }

    PROP_TYPES = {
        'vessel': VESSEL_PROP_TYPE,
        'time': float,
        'temp': float,
        'waste_vessel': str,
        'continue_heatchill': bool,
        'vacuum': str,
        'vessel_type': str,
        'vessel_has_stirrer': bool,
        'collector': str,
        'pneumatic_controller': str,
        'removes': float,
        'pressure': float,
        'foward_modules': List[str],
    }

    INTERNAL_PROPS = [
        'vacuum',
        'vessel_type',
        'vessel_has_stirrer',
        'collector',
        'pneumatic_controller',
        'removes'
    ]

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
        'pressure': PRESSURE_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        collector: str = None,
        waste_vessel: Optional[str] = None,
        time: Optional[float] = 'default',
        temp: Optional[float] = 'default',
        continue_heatchill: Optional[bool] = 'default',
        removes: Optional[float] = 'default',

        # Internal properties
        pressure: Optional[str] = 'default',
        vacuum: Optional[str] = None,
        vessel_type: Optional[str] = None,
        vessel_has_stirrer: Optional[bool] = True,
        pneumatic_controller: str = None,
        foward_modules: List[str] = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def sanity_checks(self, graph: Dict) -> List[Optional[Any]]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return []

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        # Obtain waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self.vessel, CHEMPUTER_WASTE)

        # Determine if the vessel has a stirrer attached
        if get_vessel_stirrer(graph, self.vessel):
            self.vessel_has_stirrer = True
        else:
            self.vessel_has_stirrer = False

         # Obtain the collector vessel if not defined
        if not self.collector:
            _, self.collector = get_trap_waste(graph)

        # Get pneumatic controller to stop sensors
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)

        # Get foward modules of the current vessel
        if not self.foward_modules:
            _, _, self.foward_modules, self.ports_foward =\
            get_reactionware_tree(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if self.temp:
            return (
                # self.get_sensor_new_interval()
                self.get_empty_cartridge_steps()
                + self.get_start_heatchill_steps()
                + self.get_stop_stir_steps()
                + self.get_apply_vacuum_steps()
                # + self.get_restart_sensor_steps()
            )
        else:
            return (
                self.get_empty_cartridge_steps()
                + self.get_stop_stir_steps()
                + self.get_apply_vacuum_steps()
            )

    def get_sensor_new_interval(self) -> List[Optional[Step]]:
        """Get CStopSensor steps required

        Returns:
            List[Optional[Step]]: StopSensors steps 
        """

        # Get HeatChill step if a temperature is defined, else []
        return ([
            StopMonitorPressure(
                vessel=self.vessel
            )])

    def get_restart_sensor_steps(self) -> List[Optional[Step]]:
        """Get CStopSensor steps required

        Returns:
            List[Optional[Step]]: StopSensors steps 
        """

        # Get HeatChill step if a temperature is defined, else []
        return ([
            RestartMonitorPressure(
                vessel=self.vessel
            )])

    def get_start_heatchill_steps(self) -> List[Optional[Step]]:
        """Get HeatChill steps required

        Returns:
            List[Optional[Step]]: HeatChill steps if needed, else []
        """

        # Get HeatChill step if a temperature is defined, else []
        return ([
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=True
            )
        ] if self.temp is not None else [])

    def get_stop_stir_steps(self) -> List[Optional[Step]]:
        """Get steps associated with stopping attached stirrers

        Returns:
            List[Optional[Step]]: StopStir steps if the vessel has a stirrer,
                                else []
        """

        # Return StopStir if the vessel has a stirrer attached, else []
        return (
            [StopStir(vessel=self.vessel)]
            if self.vessel_has_stirrer
            else []
        )

    def get_apply_vacuum_steps(self) -> List[Step]:
        """Get steps associated with applying a vacuum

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

    def get_empty_cartridge_steps(self) -> List[Step]:
        """Get steps associated with applying a vacuum

        Returns:
            List[Step]: ApplyVacuum steps.
        """
        if not self.removes:
            return []

        else:
            return [
                CMove(
                    from_vessel=self.collector,
                    to_vessel=self.waste_vessel,
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40,
                    volume="12.5 mL",
                    repeats=self.removes
                )
            ]

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'temp': [item for item in [self.temp] if item is not None],
            }
        }
