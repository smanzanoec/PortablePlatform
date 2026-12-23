"""
.. module:: steps_synthesis.adjust_ph
    :platform: Unix, Windows
    :synopsis: Dynamic XDL step for adjusting the pH of a reaction vessel.

"""
from typing import Dict

from xdl.steps import AbstractBaseStep
from xdl.constants import DONE

class MockMeasure(AbstractBaseStep):
    """Mock step for implementing the measurement of a sensor.

    Note:
        This method is currently just a stub with absolutely zero implementation
        of hardware control. This is purely to validate the repeat step and
        in XDL.
        This step requires an implementation and refinement.

    Args:
        None
    """

    PROP_TYPES = {"target_repeats": int, "count_info": Dict}
    DEFAULT_PROPS = {"target_repeats": 1, "count_info": None}

    INTERNAL_PROPS = ['count_info']

    def __init__(
        self,
        target_repeats='default',
        count_info='default',
        **kwargs
    ):
        super().__init__(locals())
        self.counter = 0

    def execute(self, chempiler, logger=None, level=0) -> bool:
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """
        # Adding an object in context to keep track of the loop-depth and count
        # It's a list of dicts with the step_id, count and target number of reps
        if not self.context.count_info:
            self.context.update(count_info=[])

        self.counter = self.counter + 1

        # keeping track of the step with it's id
        info = {
            'mock_measure_id': id(self),
            'counter': self.counter,
            'target': self.target_repeats
        }

        self.count_info = info

        if self.counter == self.target_repeats:
            self.counter = 0
            self.count_info = None
            return DONE
        return True
