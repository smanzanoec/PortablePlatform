from typing import Optional, Dict, Any, List

from xdl.steps.base_steps import AbstractStep, Step
from ..base_step import ChemputerStep
from ..steps_base import (
    CStir,
    CSetStirRate,
    CStopStir,
    CWait
)
from .general import Wait
from ...utils.execution import get_vessel_stirrer, get_vessel_type
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TIME_PROP_LIMIT
)
from ...utils.prop_limits import VESSEL_TYPE_PROP_LIMIT

class SetStirRate(ChemputerStep, AbstractStep):
    """Set stir rate. Works on rotavap, reactor or filter.

    Args:
        vessel (str): Vessel to set stir rate for.
        stir_speed (float): Stir rate in RPM
        vessel_type (str): Given internally. 'filter', 'rotavap' or 'reactor'.
    """

    INTERNAL_PROPS = [
        'vessel_type',
    ]

    PROP_TYPES = {
        'vessel': str,
        'stir_speed': float,
        'vessel_type': str,
    }

    PROP_LIMITS = {
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        stir_speed: float,

        # Internal properties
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

        # Set rotation speed if a rotavap
        return [
            CSetStirRate(
                vessel=self.vessel,
                stir_speed=self.stir_speed
            )
        ]

class StartStir(ChemputerStep, AbstractStep):
    """Start stirring given vessel.

    Args:
        vessel (str): Vessel name to stir.
        stir_speed (int, optional): Speed in RPM to stir at.
    """

    DEFAULT_PROPS = {
        'stir_speed': '200 RPM',
    }

    INTERNAL_PROPS = [
        'vessel_type'
    ]

    PROP_TYPES = {
        'vessel': str,
        'stir_speed': float,
        'vessel_type': str,
    }

    PROP_LIMITS = {
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        stir_speed: Optional[float] = 'default',

        # Internal properties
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

        return [
            CStir(vessel=self.vessel),
            CSetStirRate(vessel=self.vessel,
                        stir_speed=self.stir_speed),
        ]

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get the requirements needed for this step

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {
            'vessel': {
                'stir': True
            }
        }

class StopStir(ChemputerStep, AbstractStep):
    """Stop stirring given vessel.

    Args:
        vessel (str): Vessel name to stop stirring.
        vessel_has_stirrer (bool): True if vessel has stirrer, otherwise False.
            The point of this is that StopStir can be used and if there is no
            stirrer then it is just ignored rather than an error being raised.
    """

    INTERNAL_PROPS = [
        'vessel_type',
        'vessel_has_stirrer',
    ]

    PROP_TYPES = {
        'vessel': str,
        'vessel_type': str,
        'vessel_has_stirrer': bool
    }

    PROP_LIMIT = {
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,

        # Internal properties
        vessel_type: str = None,
        vessel_has_stirrer: bool = True,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """

        # Check if the vessel has a stirrer attached
        self.vessel_has_stirrer = (
            True if get_vessel_stirrer(graph, self.vessel)
            else False
        )

    def get_steps(self) -> Optional[List[Step]]:
        """Get the list of steps/base steps to execute.

        Returns:
            Optional[List[Step]]: Steps to execute. None if no stirrer
        """

        # Stop stirring if stirrer is present
        if self.vessel_has_stirrer:
            return [CStopStir(vessel=self.vessel)]

        # No stirrer present
        return []

class Stir(ChemputerStep, AbstractStep):
    """Stir given vessel for given time at room temperature.

    Args:
        vessel (str): Vessel to stir.
        time (float): Time to stir for.
        continue_stirring (bool): Continue stirring after stirring time elapses.
        stir_speed (float): Stir rate in RPM.
        vessel_type (str): Given internally. 'reactor', 'filter', 'rotavap',
            'flask' or 'separator'.
    """

    DEFAULT_PROPS = {
        'stir_speed': '200 RPM',
        'continue_stirring': False,
    }

    INTERNAL_PROPS = [
        'vessel_type'
    ]

    PROP_TYPES = {
        'vessel': str,
        'time': float,
        'continue_stirring': bool,
        'stir_speed': float,
        'vessel_type': str,
    }

    PROP_LIMITS = {
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float,
        continue_stirring: bool = 'default',
        stir_speed: Optional[float] = 'default',

        # Internal properties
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
            StartStir(vessel=self.vessel,
                      stir_speed=self.stir_speed),
            CWait(time=self.time),
        ]
        # Stirring should continue, return
        if self.continue_stirring is True:
            return steps
        # Stirring should stop, add a StopStir
        else:
            steps.append(StopStir(vessel=self.vessel))
            return steps

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get the requirements needed for this step

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {
            'vessel': {
                'stir': True,
            }
        }
