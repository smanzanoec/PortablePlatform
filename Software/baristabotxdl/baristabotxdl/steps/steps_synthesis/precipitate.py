from typing import List, Dict, Any, Optional

from xdl.steps.base_steps import AbstractStep, Step
from xdl.utils.prop_limits import TEMP_PROP_LIMIT, TIME_PROP_LIMIT
from ..base_step import ChemputerStep
from ..steps_utility import Stir, HeatChillToTemp

class Precipitate(ChemputerStep, AbstractStep):
    """Step to cause precipitation by changing temperature and stirring for some
    time.

    Args:
        vessel (str): Cartridge to trigger precipitation in.
        temp (float): Optional. Temperature to chill to to cause precipitation.
            If not given room temperature is used.
        time (float): Optional.  Time to stir the cartridge for after temp is reached.
    """

    DEFAULT_PROPS = {
        'temp': '25°C',
        'time': '60 mins',
    }

    PROP_TYPES = {
        'vessel': str,
        'temp': float,
        'time': float
    }

    PROP_LIMITS = {
        'temp': TEMP_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        temp: Optional[float] = 'default',
        time: Optional[float] = 'default',
        **kwargs
    ) -> None:
        super().__init__(locals())

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp, 
                stir=True),
            Stir(vessel=self.vessel,
                time=self.time),
        ]

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'temp': [self.temp]
            }
        }
