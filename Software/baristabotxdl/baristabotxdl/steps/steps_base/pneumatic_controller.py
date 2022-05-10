from typing import List, Tuple, Dict
from xdl.steps.utils import FTNDuration

from xdl.steps.base_steps import AbstractBaseStep
from ...utils.prop_limits import PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT
)
from ..base_step import ChemputerStep

class CSwitchVacuum(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to vacuum supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'port': int,
    }

    PROP_LIMITS = {
        'port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        port: int,
        **kwargs
    ):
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
        pneumatic_controller = chempiler[self.pneumatic_controller]
        pneumatic_controller.switch_vacuum(self.port)
        return True

class CSwitchArgon(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController switch given port to argon supply.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply argon from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'port': int,
    }

    PROP_LIMITS = {
        'port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        port: int,
        pump: bool=True,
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
        'pneumatic_controller': str,
        'port': int,
        'on': bool,
    }

    PROP_LIMITS = {
        'port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        port: int,
        on: bool = True,
        **kwargs
    ):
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
        'pneumatic_controller': str,
        'on': bool,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        on: bool = True,
        **kwargs
    ):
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
        pneumatic_controller = chempiler[self.pneumatic_controller]
        pneumatic_controller.switch_pump(self.on)
        
        return True
        
class CMonitorPressure(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController monitor pressure in cartridges with
    pressure sensors.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to monitor pressure from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'port': int,
    }

    PROP_LIMITS = {
        'port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        port: str,
        pneumatic_controller: str,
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
        chempiler.manifold.monitor_pressure(manifold = self.pneumatic_controller,
                                            channel = self.port)
        return True

class CStopMonitorPressure(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController stops monitoring pressure sensors.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
    }

    def __init__(
        self,
        pneumatic_controller: str,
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
        chempiler.manifold.stop_sensors(manifold = self.pneumatic_controller)
        return True

class CRestartMonitorPressure(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController stops monitoring pressure sensors.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
    }

    def __init__(
        self,
        pneumatic_controller: str,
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
        chempiler.manifold.restart_sensors(manifold = self.pneumatic_controller)
        return True

class CTransferTo(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController read pressure and slopes
     to determine when the siphon transfer is done.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        sensors (list): List of ports of PneumaticController to monitor pressure from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'sensors': list,
    }

    def __init__(
        self,
        sensors: list,
        pneumatic_controller: str,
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
        chempiler.manifold.wait_for_filtration(manifold = self.pneumatic_controller,
                                                sensors = self.sensors)
        return True

class CWaitForStabilization(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController read pressure and slopes
     to determine when the pressure equilibrated.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        sensors (list): List of ports of PneumaticController to monitor pressure from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'sensors': list,
    }

    def __init__(
        self,
        sensors: list,
        pneumatic_controller: str,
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
        chempiler.manifold.wait_for_stabilization(manifold = self.pneumatic_controller)
        return True

class CEvaporate(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController read pressure and slopes 
    to determine when evaporation of given solvent is done.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to monitor.
        sensors (list): List of sensors ports for monitoring
    """
    
    PROP_TYPES = {
        'solvent': str,
        'pneumatic_controller': str,
        'sensors': list,
    }


    def __init__(
        self,
        solvent: str,
        pneumatic_controller: str,
        sensors: list,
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
        chempiler.manifold.wait_for_evaporation(manifold = self.pneumatic_controller,
                                                sensors = self.sensors,
                                                solvent = self.solvent)
        return True

class CSwitchStirrer(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController turn on/off the stirrer fan.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
        port (int): Port of PneumaticController to supply vacuum from.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'on': bool,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        on: bool = True,
        **kwargs
    ):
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
        pneumatic_controller = chempiler[self.pneumatic_controller]
        pneumatic_controller.switch_stirrer(self.on)
        
        return True

class CIntervalReading(ChemputerStep, AbstractBaseStep):
    """Using PneumaticController modify interval reading for pressure sensors.

    Args:
        pneumatic_controller (str): Name of PneumaticController node.
    """

    PROP_TYPES = {
        'pneumatic_controller': str,
        'interval': int,
    }

    def __init__(
        self,
        pneumatic_controller: str,
        interval: int,
        **kwargs
    ):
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
        pneumatic_controller = chempiler[self.pneumatic_controller]
        pneumatic_controller.interval_reading(interval=self.interval)
        
        return True

class CPulse(ChemputerStep, AbstractBaseStep):
    """Delays execution of the script for a set amount of time. This command
    will immediately reply with an estimate of when the waiting will be
    finished, and also give regular updates indicating that it is still alive.

    Args:
        time (int): Time to wait in seconds.
    """
    
    INTERNAL_PROPS = [
        'port',
        'manifold'
    ]
    
    PROP_TYPES = {
        'port': int,
        'time': float,
        'pulse_time': float,
        'sleep_time': float,
        'manifold': str
    }

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        manifold: str,
        port: str,
        time: float,
        pulse_time: float,
        sleep_time: float,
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

        return [], [], []

    def execute(self, chempiler, logger=None, level=0) -> bool:
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """

        chempiler.manifold.pulse(
            manifold = self.manifold,
            wait_time=self.time,
            pulse_time = self.pulse_time,
            sleep_time = self.sleep_time,
            channel = self.port,
        )
        return True

    def duration(self, graph: Dict) -> float:
        """Calculatres the duration of the step.

        Args:
            graph (Dict): Chempuer graph to check

        Returns:
            float: Duration of the step.
        """

        return FTNDuration(0, 60, 60 * 3)

class CPulseTransfer(ChemputerStep, AbstractBaseStep):
    """Delays execution of the script for a set amount of time. This command
    will immediately reply with an estimate of when the waiting will be
    finished, and also give regular updates indicating that it is still alive.

    Args:
        time (int): Time to wait in seconds.
    """
    
    DEFAULT_PROPS = {
        'pulse_time': '2 seconds',
        'sleep_time': '10 seconds',
    }

    INTERNAL_PROPS = [
        'port',
        'manifold'
    ]
    
    PROP_TYPES = {
        'port': int,
        'pulse_time': float,
        'sleep_time': float,
        'manifold': str
    }

    def __init__(
        self,
        manifold: str,
        port: str,
        pulse_time: float = 'default',
        sleep_time: float = 'default',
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

        return [], [], []

    def execute(self, chempiler, logger=None, level=0) -> bool:
        """Executes the XDL step.

        Args:
            chempiler (Chempiler): Chempiler object
            logger (Logger, optional): Logging object. Defaults to None.
            level (int, optional): Logging level. Defaults to 0.

        Returns:
            bool: Step executed successfully.
        """

        chempiler.manifold.pulse_transfer(
            manifold = self.manifold,
            pulse_time = self.pulse_time,
            sleep_time = self.sleep_time,
            channel = self.port,
        )
        return True

    def duration(self, graph: Dict) -> float:
        """Calculatres the duration of the step.

        Args:
            graph (Dict): Chempuer graph to check

        Returns:
            float: Duration of the step.
        """

        return FTNDuration(0, 60, 60 * 3)