from typing import Optional, List, Dict, Any
from xdl.steps.base_steps import Step, AbstractStep
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT,
)
from ..base_step import ChemputerStep
from ..steps_utility import (
    Wait,
    HeatChillToTemp,
    StopHeatChill,
    StartStir,
    StopStir,
    WaitWhilePulse)
from ...utils.execution import get_vessel_type

class HeatChill(ChemputerStep, AbstractStep):
    """Heat or chill cartridge to given temp for given time.

    Args:
        vessel (str): Vessel to heat/chill.
        temp (float): Temperature to heat/chill vessel to in °C.
        time (float): Time to heat/chill vessel for in seconds.
        stir (bool): True if step should be stirred, otherwise False.
        stir_speed (float): Speed to stir at in RPM. Only use if stir == True.
    """

    DEFAULT_PROPS = {
        'stir': True,
        'stir_speed': '200 RPM',
        'closed': False,
        'pulse_time': '0.1 seconds',
        'sleep_time': '10 seconds'
    }

    PROP_TYPES = {
        'vessel': str,
        'temp': float,
        'time': float,
        'stir': bool,
        'stir_speed': float,
        'vessel_type': str,
        'pulse': bool,
        'closed': bool,
        'pulse_time': float,
        'sleep_time': float,
    }

    INTERNAL_PROPS = [
        'vessel_type',
        'pulse',
        'closed',
        'pulse_time',
        'sleep_time'
    ]

    PROP_LIMITS = {
        'temp': TEMP_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        temp: float,
        time: float,
        stir: bool = 'default',
        stir_speed: float = 'default',
        closed: bool = 'default',
        
        # Internal properties
        pulse: Optional[bool] = None,
        pulse_time: Optional[float] = 'default',
        sleep_time: Optional[float] = 'default',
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


    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            # Heat or Chill the vessel
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=self.stir,
                stir_speed=self.stir_speed,
            ),
            # Stop Heating or chilling
            StopHeatChill(vessel=self.vessel),
        ]
        # Insert a StartStir step at beginning if stirring required
        if self.stir:
            steps.insert(
                0,
                StartStir(
                    vessel=self.vessel,
                    stir_speed=self.stir_speed)
            )

        # Add in a StopStir step at beginning if stirring not required
        else:
            steps.insert(
                0,
                StopStir(
                    vessel=self.vessel)
            )

        # Wait for required time while pulsing sensors
        if self.pulse:
            steps.insert(
                2,
                WaitWhilePulse(
                    vessel=self.vessel,
                    time=self.time,
                    pulse_time=self.pulse_time,
                    sleep_time=self.sleep_time
                    )
            )
        # Wait for required time
        else:
            steps.insert(
                2,
                Wait(
                    time=self.time,
                    vessel=self.vessel,
                    closed=self.closed)
            )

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
            }
        }
