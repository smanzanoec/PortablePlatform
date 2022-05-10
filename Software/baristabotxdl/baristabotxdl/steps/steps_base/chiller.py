from typing import List, Dict, Tuple
from xdl.steps.utils import FTNDuration
from xdl.steps.base_steps import AbstractBaseStep
from xdl.utils.prop_limits import (
    TEMP_PROP_LIMIT, TIME_PROP_LIMIT, PERCENT_RANGE_PROP_LIMIT
)
from ..base_step import ChemputerStep

class CStartChiller(ChemputerStep, AbstractBaseStep):
    """Starts the recirculation chiller.

    Args:
        vessel (str): Vessel to chill. Name of the node the chiller is attached
        to.
    """

    PROP_TYPES = {
        'on': bool,
        'pneumatic_controller': str
    }

    def __init__(self, 
                on: bool = True,
                pneumatic_controller: str = None,
                **kwargs
            ) -> None:
        super().__init__(locals())

    def locks(self, chempiler):
        """Returns a series of locked nodes used by the Paralleliser.

        Args:
            chempiler (Chempiler): Chempiler object

        Returns:
            Tuple[List[str], List[str], List[str]]: Locked nodes in the order:
                                    1.) Current Locks -- Currently locked
                                    2.) Ongoing locks -- Continually locked
                                    3.) Unlocks -- Unlocked
        """
        return [self.pneumatic_controller], [], []

    def execute(self, chempiler, logger=None, level=0):
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """
        chempiler.manifold.cooling_unit(manifold=self.pneumatic_controller,
                                        on=self.on)
        return True

class CStopChiller(ChemputerStep, AbstractBaseStep):
    """Stops the recirculation chiller.

    Args:
        Pneumatic_controller (str): Manifold attached to baristabot

    """

    PROP_TYPES = {
        'on': bool,
        'pneumatic_controller': str
    }

    def __init__(
        self,
        on: bool = False,
        pneumatic_controller: str = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def locks(self, chempiler) -> Tuple[List[str], List[str], List[str]]:
        """Returns a series of locked nodes used by the Paralleliser.

        Args:
            chempiler (Chempiler): Chempiler object

        Returns:
            Tuple[List[str], List[str], List[str]]: Locked nodes in the order:
                                    1.) Current Locks -- Currently locked
                                    2.) Ongoing locks -- Continually locked
                                    3.) Unlocks -- Unlocked
        """
        return [self.pneumatic_controller], [], []

    def execute(self, chempiler, logger=None, level=0) -> bool:
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """
        chempiler.manifold.cooling_unit(manifold=self.pneumatic_controller,
                                        on=self.on)
        return True

class CChillerWaitForTemp(ChemputerStep, AbstractBaseStep):
    """Delays the script execution until the current temperature of the chiller
    is within 0.5°C of the setpoint.

    Args:
        vessel (str): Vessel to wait for temperature. Name of the node the
            chiller is attached to.
    """

    PROP_TYPES = {
        'vessel': str
    }

    def __init__(self, vessel: str, **kwargs) -> None:
        super().__init__(locals())

    def locks(self, chempiler):
        """Returns a series of locked nodes used by the Paralleliser.

        Args:
            chempiler (Chempiler): Chempiler object

        Returns:
            Tuple[List[str], List[str], List[str]]: Locked nodes in the order:
                                    1.) Current Locks -- Currently locked
                                    2.) Ongoing locks -- Continually locked
                                    3.) Unlocks -- Unlocked
        """
        return [self.vessel], [], []

    def duration(self, graph):
        return FTNDuration(0, 3600, 3600 * 3)

    def execute(self, chempiler, logger=None, level=0):
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """
        chempiler.stirrer.wait_for_temp(self.vessel)
        return True
