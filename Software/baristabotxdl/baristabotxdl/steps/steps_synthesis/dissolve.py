from typing import Optional, List, Dict, Any
from xdl.steps.base_steps import Step, AbstractStep
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT,
)
from ..base_step import ChemputerStep
from ..steps_utility import Wait, HeatChillToTemp, StopHeatChill

from .add import Add
from ...utils.execution import get_reagent_vessel, get_vessel_type
from ...utils.prop_limits import VESSEL_TYPE_PROP_LIMIT, PORT_PROP_LIMIT

class Dissolve(ChemputerStep, AbstractStep):
    """Dissolve contents of cartridge with given solvent.

    Args:
        vessel (str): cartridge to dissolve contents in.
        solvent (str): Solvent to dissolve contents of cartridge with.
        volume (float): Volume of solvent to use.
        temp (float): Temperature to stir at. Optional.
        time (float): Time to stir for. Optional.
        stir_speed (float): Speed to stir at in RPM.
        solvent_vessel (str): Given internally. Flask containing solvent.
        vessel_type (str): Given internally. 'reactor', 'filter', 'rotavap',
            'flask' or 'separator'.
    """

    DEFAULT_PROPS = {
        'time': '20 minutes',
        'temp': '35°C',
        'stir_speed': '200 RPM',
    }

    PROP_TYPES = {
        'vessel': str,
        'solvent': str,
        'volume': float,
        'port': str,
        'temp': float,
        'time': float,
        'stir_speed': float,
        'solvent_vessel': str,
        'vessel_type': str
    }

    INTERNAL_PROPS = [
        'solvent_vessel',
        'vessel_type',
    ]

    PROP_LIMITS = {
        'volume': VOLUME_PROP_LIMIT,
        'port': PORT_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        solvent: str,
        volume: float,
        port: Optional[str] = None,
        temp: Optional[float] = 'default',
        time: Optional[float] = 'default',
        stir_speed: Optional[float] = 'default',

        # Internal properties
        solvent_vessel: Optional[str] = None,
        vessel_type: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        # Obtain solvent vessel if not defined
        if not self.solvent_vessel:
            self.solvent_vessel = get_reagent_vessel(graph, self.solvent)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            Add(reagent=self.solvent,
                volume=self.volume,
                vessel=self.vessel,
                port=self.port),
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=True,
                stir_speed=self.stir_speed),
            Wait(
                time=self.time,
                vessel=self.vessel
            ),
            StopHeatChill(vessel=self.vessel),
        ]
        return steps

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
                'temp': [self.temp],
                'stir': True,
            }
        }
        
    def scale(self, scale: float):
        """Scale volumes and/or masses by a given factor

        Args:
            scale (float): Scaling factor
        """
        self.scale *= scale
