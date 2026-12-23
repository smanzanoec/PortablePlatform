"""
.. module:: steps-base.chiller
    :platform: Unix, Windows
    :synopsis: Base steps for the chiller

"""

from xdl.steps.base_steps import AbstractBaseStep
from xdl.steps.utils import FTNDuration

from baristabotxdl.steps.base_step import ChemputerStep


class CStartChiller(ChemputerStep, AbstractBaseStep):
    """Starts the recirculation chiller.

    Args:
        vessel (str): Vessel to chill. Name of the node the chiller is attached
        to.
    """

    PROP_TYPES = {"on": bool, "pneumatic_controller": str}

    def __init__(
        self, on: bool = True, pneumatic_controller: str = None, **kwargs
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

        pneumatic_controller = chempiler[self.pneumatic_controller]

        pneumatic_controller.cooling_unit(
            manifold=self.pneumatic_controller, on=self.on
        )

        return True


class CStopChiller(ChemputerStep, AbstractBaseStep):
    """Stops the recirculation chiller.

    Args:
        Pneumatic_controller (str): Manifold attached to baristabot
    """

    PROP_TYPES = {"pneumatic_controller": str}

    def __init__(self, pneumatic_controller: str = None, **kwargs) -> None:
        super().__init__(locals())

    def locks(self, chempiler) -> tuple[list[str], list[str], list[str]]:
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

        pneumatic_controller = chempiler[self.pneumatic_controller]
        pneumatic_controller.stop_temperature_regulation()

        return True


class WaitForTemp(ChemputerStep, AbstractBaseStep):
    """Delays the script execution until the current temperature of the
    chiller is within 0.5°C of the setpoint.

    Args:
        vessel (str): Vessel to wait for temperature. Name of the node the
            chiller is attached to.
    """

    PROP_TYPES = {"vessel": str}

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
