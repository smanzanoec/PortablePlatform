import logging
from typing import List, Dict

from xdl.constants import DONE
from xdl.steps.core.abstract_step import AbstractStep, Step
from xdl.steps.special import Callback

from ...utils.prop_limits import MEASUREMENT_PROP_LIMIT


class AbstractMonitorStep(AbstractStep):
    """
    Abstract class for all 'Monitor' steps. Such steps should continue
    to measure until a certain threshold is reached.
    Upon reaching that threshold, a XDLStatus of DONE
    (found in constants.py) should be returned.

    Such steps can be used in conjunction with 'Repeats', where no
    'repeats' number is set. Repeat will continue to repeat the child
    steps until the XDLStatus of DONE is returned.

    This mechanism is recommended as a replacement for the deprecated dynamic
    step AddDynamic and any future steps which depend on sensor readings.

    Args:
        target (str): target vessel to measure.
        quantity (str): Quantity of the reading.
        min (float): Minimum threshold that must be reached
            to continue.
        max (float): Maximum threshold that should not be exceeded.
    """

    PROP_TYPES = {
        'target': str,
        'quantity': str,
        'min': MEASUREMENT_PROP_LIMIT,
        'max': MEASUREMENT_PROP_LIMIT,
    }

    DEFAULT_PROPS = {
        'min': None,
        'max': None,
    }

    def execute(
        self,
        platform_controller,
        logger: logging.Logger = None,
        level: int = 0,
        async_steps: List[str] = [],
        step_indexes: List[int] = None,
        tracer: List[Dict] = None
    ) -> bool:
        if (
            hasattr(platform_controller, 'simulation')
            and platform_controller.simulation is True
        ):
            self.get_steps = self.get_simulation_steps
            self._update_steps()

        return super().execute(
            platform_controller=platform_controller,
            logger=logger,
            level=level,
            async_steps=async_steps,
            step_indexes=step_indexes,
            tracer=tracer
        )

    def get_simulation_steps(self) -> List[Step]:
        """ In simulation, no sensor readings.
        Create DummyStep that returns DONE immediately.
        """
        return [Callback(lambda: DONE)]
