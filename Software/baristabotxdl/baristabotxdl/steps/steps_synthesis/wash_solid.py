from typing import Optional, Union, List, Dict, Any
from xdl.steps.base_steps import Step, AbstractStep
from xdl.utils.prop_limits import (
    VOLUME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT,
    BOOL_PATTERN,
    PropLimit
)
from ..base_step import ChemputerStep
from .add import Add
from ..utils import get_vacuum_valve_reconnect_steps
from ...localisation import HUMAN_READABLE_STEPS
from ..steps_synthesis import Filter
from ..steps_utility import (
    Wait,
    StartStir,
    StopStir,
    StartVacuum,
    StopVacuum,
    Stir,
    HeatChillToTemp,
    StopHeatChill,
)
from ..steps_base import CMove, CConnect
from ...constants import (
    DEFAULT_FILTER_ANTICLOGGING_ASPIRATION_SPEED,
    CHEMPUTER_WASTE,
)
from ...utils.execution import (
    get_nearest_node,
    get_vessel_type,
    get_trap_waste)
from ...utils.prop_limits import (
    VALVE_PORT_PROP_LIMIT, VESSEL_TYPE_PROP_LIMIT
)

class WashSolid(ChemputerStep, AbstractStep):
    """Wash filter cake with given volume of given solvent.

    Args:
        vessel (str): Vessel containing contents to wash.
        solvent (str): Solvent to wash with.
        volume (float): Volume of solvent to wash with.
        temp (float): Optional. Temperature to perform wash at.
        stir (Union[float, str]): True, 'solvent' or False. True means stir from
            the start until the solvent has been removed. 'solvent' means stir
            after the solvent has been added and stop before it is removed.
            False means don't stir.
        stir_time (float): Time to stir for after solvent has been added. Only
            relevant if stir is True or 'solvent'.
        stir_speed (float): Speed to stir at in RPM. Only relevant if stir is
            True or 'solvent'.
        waste_vessel (str): Given internally. Vessel to send waste to.
        vessel_type (str): Given internally. 'reactor', 'filter', 'rotavap',
            'flask' or 'separator'.
    """

    DEFAULT_PROPS = {
        'washes': '1',
        'volume': '20 mL',
        'stir': True,
        'stir_time': '30 seconds',
        'stir_speed': '200 RPM',
        'anticlogging': False,
    }

    PROP_TYPES = {
        'vessel': str,
        'solvent': str,
        'collector': str,
        'washes': int,
        'volume': float,
        'temp': float,
        'stir': Union[bool, str],
        'stir_time': float,
        'stir_speed': float,
        'anticlogging': bool,
        'waste_vessel': str,
        'vessel_type': str,
    }

    INTERNAL_PROPS = [
        'waste_vessel',
        'vessel_type',
        'collector'
    ]

    ALWAYS_WRITE = [
        'volume',
    ]

    PROP_LIMITS = {
        'volume': VOLUME_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
        'stir': PropLimit(
            r'(' + BOOL_PATTERN + r'|solvent)',
            hint='Expecting one of "true", "false" or "solvent".',
            default='True'
        ),
        'stir_time': TIME_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        solvent: str,
        collector: str = None,
        washes: Optional[int] = 'default',
        volume: Optional[float] = 'default',
        temp: Optional[float] = None,
        stir: Optional[Union[bool, str]] = 'default',
        stir_time: Optional[float] = 'default',
        stir_speed: Optional[float] = 'default',
        anticlogging: Optional[bool] = 'default',

        # Internal properties
        waste_vessel: Optional[str] = None,
        vessel_type: Optional[str] = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self.vessel, CHEMPUTER_WASTE)

        if not self.vessel_type:
            self.vessel_type = get_vessel_type(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps=[]

        # Set up washes range
        n_washes = range(self.washes)

        # If it is the first wash, prime tubings, else don't prime
        for wash in n_washes:
            if wash == n_washes[0]:
                steps.extend([
                    Add(
                        vessel=self.vessel,
                        reagent=self.solvent,
                        volume=self.volume),
                    Stir(
                        vessel=self.vessel,
                        time=self.stir_time,
                        stir_speed=self.stir_speed),
                    Filter(
                        filter_vessel=self.vessel,)
                    ])           
            else:
                steps.extend([
                    Add(
                        vessel=self.vessel,
                        reagent=self.solvent,
                        volume=self.volume,
                        prime=False),
                    Stir(
                        vessel=self.vessel,
                        time=self.stir_time,
                        stir_speed=self.stir_speed),
                    Filter(
                         filter_vessel=self.vessel)
                    ])
        
        return steps

    def human_readable(self, language='en'):
        """Show repeats in solvent volume like 'ethanol (3 × 50 mL)'."""

        # English uses new conditional human readable template system
        if language == 'en':
            return super().human_readable(language=language)

        # Non english languages use old human readable template system
        props = self.formatted_properties()
        if 'repeat' in props and int(self.repeat) > 1:
            props['volume'] = f"{self.repeat} × {props['volume']}"
        try:
            return HUMAN_READABLE_STEPS['WashSolid'][language].format(**props)
        except KeyError:
            return self.name

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'stir': self.stir is False,
            }
        }

    def scale(self, scale: float):
        """Scale volumes and/or masses by a given factor

        Args:
            scale (float): Scaling factor
        """
        self.volume *= scale
