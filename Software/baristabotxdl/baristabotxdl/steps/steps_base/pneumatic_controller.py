"""
.. module:: steps-base.pneumatic-controller
    :platform: Unix, Windows
    :synopsis: Base steps for pneumatic panel

"""

from typing import Optional

# XDL
from xdl.steps.base_steps import AbstractBaseStep

from baristabotxdl.steps.base_step import ChemputerStep

# Relative
from baristabotxdl.utils.prop_limits import PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT


class CSwitchVacuum(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to vacuum supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
        pump_pwm (int): PWM value for the micropump
    """

    PROP_TYPES = {
        "pneumatic_controller": str,
        "port": int,
        "pump_pwm": int,
    }

    PROP_LIMITS = {
        "port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        port: int,
        pump_pwm: Optional[int] = 255,
        **kwargs,
    ):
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
        pneumatic_controller.switch_vacuum(self.port, self.pump_pwm)
        return True


class CSwitchArgon(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to argon supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply argon from.
    """

    PROP_TYPES = {
        "pneumatic_controller": str,
        "port": int,
    }

    PROP_LIMITS = {
        "port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self, pneumatic_controller: str, port: int, pump: bool = True, **kwargs
    ) -> None:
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
        pneumatic_controller.switch_nitrogen(self.port)
        return True


class CSwitchEmpty(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to no supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
    """

    PROP_TYPES = {
        "pneumatic_controller": str,
        "port": int,
        "on": bool,
    }

    PROP_LIMITS = {
        "port": PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(self, pneumatic_controller: str, port: int, on: bool = True, **kwargs):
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
        pneumatic_controller.switch_empty(self.port, self.on)

        return True


class CSwitchPump(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to no supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
    """

    PROP_TYPES = {
        "pneumatic_controller": str,
        "on": bool,
    }

    def __init__(self, pneumatic_controller: str, on: bool = True, **kwargs):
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
        pneumatic_controller.switch_pump(self.on)

        return True


class CTransferTo(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController read pressure and slopes to determine
    when the siphon transfer is done.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        sensors (list): List of ports of PneumaticController to monitor pressure from.
    """

    PROP_TYPES = {
        "pneumatic_controller": str,
        "sensors": list,
    }

    def __init__(self, sensors: list, pneumatic_controller: str, **kwargs) -> None:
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
        pneumatic_controller.wait_for_filtration()

        return True


class CEvaporate(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController read pressure and slopes to determine
    when evaporation of given solvent is done.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to monitor.
        sensors (list): List of sensors ports for monitoring
    """

    PROP_TYPES = {
        "solvent": str,
        "pneumatic_controller": str,
        "sensors": list,
    }

    def __init__(
        self, solvent: str, pneumatic_controller: str, sensors: list, **kwargs
    ) -> None:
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
        pneumatic_controller.wait_for_evaporation(
            manifold=self.pneumatic_controller,
            sensors=self.sensors,
            solvent=self.solvent,
        )

        return True


class CSwitchStirrer(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController turn on/off the stirrer fan.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
    """

    PROP_TYPES = {"pneumatic_controller": str, "on": bool, "pwm": int}

    def __init__(
        self,
        pneumatic_controller: str,
        on: bool = True,
        pwm: Optional[int] = 40,
        **kwargs,
    ):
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
        pneumatic_controller.switch_stirrer(on=self.on, pwm=self.pwm)

        return True


class CResetChannels(ChemputerStep, AbstractBaseStep):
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
        pneumatic_controller.reset_channels()

        return True
