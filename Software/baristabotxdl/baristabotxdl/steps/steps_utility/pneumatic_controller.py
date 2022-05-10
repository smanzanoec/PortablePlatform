from baristabotxdl.steps.steps_utility.stirring import StartStir
from baristabotxdl.steps.steps_base.pneumatic_controller import CPulse, CPulseTransfer
from typing import Optional, List, Dict
from xdl.steps.base_steps import AbstractStep, Step
from xdl.utils.prop_limits import TIME_PROP_LIMIT, ROTATION_SPEED_PROP_LIMIT

from ...constants import CHEMPUTER_FLASK, MONITORING_TIME_INTERVAL, TRANSFER_TIME_INTERVAL

from ...utils.execution import (
    get_pneumatic_controller,
    get_sensors_ports,
    get_reactionware_tree
)
from ...utils.prop_limits import (PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
                                  PORT_PROP_LIMIT)
from ..base_step import ChemputerStep
from ..steps_base import (
CMonitorPressure,
CSwitchArgon,
CSwitchVacuum,
CSwitchEmpty,
CSwitchPump,
CTransferTo,
CStartChiller,
CStopChiller,
CStopStir,
CStopMonitorPressure,
CRestartMonitorPressure,
CWaitForStabilization,
CIntervalReading,
CWait
)
from .general import Wait, WaitWhilePulse

class SwitchVacuum(ChemputerStep, AbstractStep):
    """Supply given cartridge with vacuum using PneumaticController.

    Args:
        vessel (str): Vessel to supply with vacuum.
        port (str): Port of vessel to supply with vacuum (Chemputer related).
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        'after_switch_wait': '15 seconds',
    }

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
    ]

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'after_switch_wait': float,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'after_switch_wait': TIME_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        after_switch_wait: float = 'default',
        port: Optional[str] = None,

        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            CSwitchVacuum(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
            ),
        ]
        return steps

class SwitchArgon(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        'after_switch_wait': '15 seconds',
    }

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'sensors'
    ]

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'after_switch_wait': float,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'sensors': List[str]
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'after_switch_wait': TIME_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: str = None,
        after_switch_wait: float = 'default',

        # Internal properties
        sensors: List[str] = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)
        
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            CSwitchArgon(
                pneumatic_controller=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
            ),
            # After swicth wait to refill with inert gas
            CWaitForStabilization(
                pneumatic_controller=self.pneumatic_controller,
                sensors=self.sensors
            )
        ]

        return steps
class SwitchEmpty(ChemputerStep, AbstractStep):
    """Supply given cartridge with vacuum using PneumaticController.

    Args:
        vessel (str): Vessel to supply with vacuum.
        port (str): Port of vessel to supply with vacuum.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        'on': True,
        'after_switch_wait': '15 seconds',
    }

    INTERNAL_PROPS = [
        'sensors',
        'pneumatic_controller',
        'pneumatic_controller_port',
    ]

    PROP_TYPES = {
        'vessel': str,
        'on': bool,
        'port': str,
        'after_switch_wait': float,
        'sensors': list,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'after_switch_wait': TIME_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        on: bool = 'default',
        after_switch_wait: float = 'default',
        port: Optional[str] = None,

        # Internal properties
        sensors: List[str] = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)
        
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        # If cutting inert gas supply
        if self.on:
            steps = [
                CSwitchEmpty(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    on=self.on
                )
            ]
        # If gas is back on, wait for stabilization before continuing
        else:
            steps = [
                CSwitchEmpty(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    on=self.on
                ),
                # After swicth wait to refill with inert gas
                CWaitForStabilization(
                    pneumatic_controller=self.pneumatic_controller,
                    sensors=self.sensors
                )
            ]
        
        return steps
class MonitorPressure(ChemputerStep, AbstractStep):
    """Monitor presseru on given port.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pressure (str): Argon pressure. 'high' or 'low'. Defaults to 'low'.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        'prewaiting_time': '20 seconds'
    }
    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'prewaiting_time'
    ]

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'prewaiting_time': float
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: str = None,
        prewaiting_time: Optional[float] = 'default',

        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            # Start monitoring pressure
            CMonitorPressure(
                port = self.pneumatic_controller_port,
                pneumatic_controller = self.pneumatic_controller,
            ),
            # Wait 1 min to collect all the data needed for slopes
            Wait(time = self.prewaiting_time)
        ]
        return steps

class StopMonitorPressure(ChemputerStep, AbstractStep):
    """Stops all threads for pressure reading.

    Args:
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
    """

    INTERNAL_PROPS = [
        'vessel',
        'pneumatic_controller',
    ]

    PROP_TYPES = {
        'vessel': str,
        'pneumatic_controller': str,
    }


    def __init__(
        self,
        vessel: str = None,
        pneumatic_controller: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            CStopMonitorPressure(pneumatic_controller = self.pneumatic_controller)
        ]
        return steps

class RestartMonitorPressure(ChemputerStep, AbstractStep):
    """Stops all threads for pressure reading.

    Args:
        vessel (str): vessel in which the opertation is taking place
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
    """

    INTERNAL_PROPS = [
        'vessel',
        'pneumatic_controller',
    ]

    PROP_TYPES = {
        'vessel': str,
        'pneumatic_controller': str,
    }

    def __init__(
        self,
        vessel: str = None,
        pneumatic_controller: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [
            CRestartMonitorPressure(pneumatic_controller = self.pneumatic_controller)
        ]
        return steps

class StartCool(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pressure (str): Argon pressure. 'high' or 'low'. Defaults to 'low'.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
    ]

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: str = None,

        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            # Safety net for now
            CStartChiller(pneumatic_controller = self.pneumatic_controller)
        ]

class StopCool(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pressure (str): Argon pressure. 'high' or 'low'. Defaults to 'low'.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
    ]

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        port: str = None,

        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [CStopChiller(pneumatic_controller = self.pneumatic_controller)]

class Transfer(ChemputerStep, AbstractStep):
    """Supply given vessel with argon using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
    """

    DEFAULT_PROPS = {
        'pulse_transfer': False,
        'stir_speed': '200 RPM',
        'stir': False,
        'pulse_time': '0.5 seconds',
        'sleep_time': '10 seconds'
    }

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'sensors',
        'path',
        'previous_modules',
        'ports_pm',
        'foward_modules',
        'ports_foward',
        'ports',
        'time',
        'pulse_transfer',
        'stir'
    ]

    PROP_TYPES = {
        'from_vessel': str,
        'to_vessel': str,
        'port': str,
        'time': float,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'sensors': List[str],
        'path': List[str],
        'ports': List[str],
        'previous_modules': List[str],
        'ports_pm': List[str],
        'foward_modules': List[str],
        'ports_foward': List[str],
        'stir_speed': float,
        'pulse_transfer': bool,
        'stir': bool,
        'pulse_time': float,
        'sleep_time': float
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
    }

    def __init__(
        self,
        from_vessel: str,
        to_vessel: str,
        time: Optional[float] = None,
        port: Optional[str] = None,

        # Internal properties
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        sensors: List[str] = None,
        path: List[str] = None,
        ports: List[str] = None,
        previous_modules: List[str] = None,
        ports_pm: List[str] = None,
        foward_modules: List[str] = None,
        ports_foward: List[str] = None,
        stir: bool = 'default',
        stir_speed: float = 'default',
        pulse_transfer: Optional[bool] = 'default',
        pulse_time: Optional[float] = 'default',
        sleep_time: Optional[float] = 'default',
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.to_vessel, self.port)
        
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)

        if not self.previous_modules:
            self.previous_modules, self.ports_pm, self.foward_modules, self.ports_foward =\
            get_reactionware_tree(graph, self.to_vessel)

        if 'reactor' in self.from_vessel:
            self.time = "20 seconds"

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []
        
        # Start stirring at 200 RPM
        if self.stir:
            steps.append(StartStir(
                vessel=self.to_vessel,
                stir_speed=self.stir_speed))
        
        # Stop Stir before transfer
        else:
            steps.append(CStopStir(vessel=self.to_vessel))

        # Pulse transfer
        if self.pulse_transfer:
            steps += self.get_pulse_transfer_steps()
        
        # Get steps for transfer to collector
        elif "collector" in self.to_vessel:
            steps += self.get_last_cartridge_steps()
        # Get steps turning off vacuum on multiple cartrdiges
        else:
            steps += self.get_neighbor_port_steps()
        
        return steps

    def get_pulse_transfer_steps(self):
        """Get the list of steps/base steps to execute
        a pulse transfer in between cartridges.

        Returns:
            List[Step]: Steps to execute.
        """

        if not self.time:
            substeps = [
            # Change interval reading to 1 second
            CIntervalReading(
                pneumatic_controller=self.pneumatic_controller,
                interval=TRANSFER_TIME_INTERVAL),
            # Track pulse transfer
            CPulseTransfer(
                manifold=self.pneumatic_controller,
                port=self.pneumatic_controller_port)
        ]

            return substeps

        else:
            substeps = [
            # Change interval reading to 1 second
            CIntervalReading(
                pneumatic_controller=self.pneumatic_controller,
                interval=TRANSFER_TIME_INTERVAL),
            # Track pulse transfer
            CPulse(
                manifold=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                time=self.time,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time),
        ]

            return substeps

    def get_neighbor_port_steps(self):
        subssteps = []
        if self.sensors:
            if self.time:
                # Increse reading speed from sensors
                subssteps.append(
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=TRANSFER_TIME_INTERVAL
                    )
                )
                # Tur off nitrogen input in all modules after (to_vessel)
                for item in self.ports_foward:
                    subssteps.append(
                        CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=item)
                    )
                # Swicth vacuum in (to_vessel)
                subssteps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port)
                )
                # Wait for a specfieied time
                subssteps.append(CWait(time=self.time))
                # Turn on nitrogen input in all modules after (to_vessel)
                for item in reversed(self.ports_foward):
                    subssteps.append(
                        CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=item,
                        on=False)
                    )                
                # Swicth off pump in (to_vessel)
                subssteps.append(
                    CSwitchPump(
                        pneumatic_controller=self.pneumatic_controller,
                        on=False)
                )
                # Tur on nitrogen input in (to_vessel)
                subssteps.append(
                        CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port)
                    )
                # After swicth wait to refill with inert gas
                subssteps.append(CWaitForStabilization(
                    pneumatic_controller=self.pneumatic_controller,
                    sensors=self.sensors
                    )
                )
                # Increse reading speed from sensors
                subssteps.append(
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=MONITORING_TIME_INTERVAL
                    )
                )

                return subssteps
            
            # if transfer has to be monitored
            else:
                # Increse reading speed from sensors
                subssteps.append(
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=TRANSFER_TIME_INTERVAL
                    )
                )    
                # Tur off nitrogen input in all modules after (to_vessel)
                for item in self.ports_foward:
                    subssteps.append(
                        CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=item)
                    )
                # Swicth vacuum in (to_vessel)
                subssteps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port)
                )
                # Wait until the transfer is determined by the pressure sensors
                subssteps.append(
                    CTransferTo(
                        sensors = self.sensors,
                        pneumatic_controller=self.pneumatic_controller)
                )
                # Tur on nitrogen input in all modules after (to_vessel)
                for item in reversed(self.ports_foward):
                    subssteps.append(
                        CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=item,
                        on=False)
                    )                
                # Swicth off pump in (to_vessel)
                subssteps.append(
                    CSwitchPump(
                        pneumatic_controller=self.pneumatic_controller,
                        on=False)
                )
                # Tur on nitrogen input in (to_vessel)
                subssteps.append(
                        CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port)
                    )
                # After swicth wait to refill with inert gas
                subssteps.append(CWaitForStabilization(
                    pneumatic_controller=self.pneumatic_controller,
                    sensors=self.sensors
                    )
                )
                # Increse reading speed from sensors
                subssteps.append(
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=MONITORING_TIME_INTERVAL
                    )
                )

                return subssteps
        else:
            return []
    
    def get_last_cartridge_steps(self):
        if self.sensors:
            # Times transfer
            if self.time:
                return [
                    # Increse reading speed from sensors
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=TRANSFER_TIME_INTERVAL
                    ),
                    # Switch to vacuum last module
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port
                    ),
                    # Wait until the transfer is determined by the pressure sensors
                    Wait(time=self.time),
                    # Switch to inert gas in to_vessel module
                    CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port
                    ),
                    # After swicth wait to refill with inert gas
                    CWaitForStabilization(
                        pneumatic_controller=self.pneumatic_controller,
                        sensors=self.sensors
                    ),
                    # Increse reading speed from sensors
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=MONITORING_TIME_INTERVAL
                    )
                ]
            # Monitor transfer
            else:
                steps = [
                    # Increse reading speed from sensors
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=TRANSFER_TIME_INTERVAL
                    ),
                    # Switch to vacuum last module
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port
                    ),
                    # Wait until the transfer is determined by the pressure sensors
                    CTransferTo(
                        sensors = self.sensors,
                        pneumatic_controller=self.pneumatic_controller,
                    ), 
                    # Switch to inert gas in to_vessel module
                    CSwitchArgon(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port
                    ),
                    # After swicth wait to refill with inert gas
                    CWaitForStabilization(
                        pneumatic_controller=self.pneumatic_controller,
                        sensors=self.sensors
                    ),
                    # Increse reading speed from sensors
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=MONITORING_TIME_INTERVAL
                    )
                ]
                return steps
        else:
            return []

class BubbleSolution(ChemputerStep, AbstractStep):
    """Supply given vessel with vacuum to bubble inert gas thorugh its solution
         using PneumaticController.

    Args:
        vessel (str): Vessel to supply with argon.
        port (str): Port of vessel to supply with argon.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        pneumatic_controller_port (str): Internal property. Port of pneumatic
            controller attached to correct port of vessel.
        waiting_time (float): time to bubble the solution 
    """

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'sensors'
    ]
    
    DEFAULT_PROPS = {
        'pulse': False,
        'pulse_time': '1 seconds',
        'sleep_time': '30 seconds'
    }

    PROP_TYPES = {
        'vessel': str,
        'port': str,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'waiting_time': float,
        'sensors': list,
        'pulse': bool,
        'pulse_time': float,
        'sleep_time': float
    }

    PROP_LIMITS = {
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        waiting_time: float,
        port: str = None,
        pulse: Optional[bool] = 'default',
        pulse_time: Optional[float] = 'default',
        sleep_time: Optional[float] = 'default',

        # Internal properties
        sensors: list = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)
        
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if self.pulse:
            steps = [
                WaitWhilePulse(
                    vessel=self.vessel,
                    time=self.waiting_time,
                    pulse_time=self.pulse_time,
                    sleep_time=self.sleep_time
                )
            ]
            
            return steps
        else:
            steps = [
                CSwitchVacuum(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port),
                CWait(time=self.waiting_time),
                CSwitchArgon(
                    pneumatic_controller=self.pneumatic_controller,
                    port=self.pneumatic_controller_port),
                CWaitForStabilization(
                    pneumatic_controller=self.pneumatic_controller,
                    sensors=self.sensors
                )
            ]
        
            return steps

class WaitForStabilization(ChemputerStep, AbstractStep):
    """Waits for pressure to stabilize in the cartrdige
    Args:
        vessel (str): Vessel to supply with argon.
        pneumatic_controller (str): Internal property. Node name of pneumatic
            controller.
        sensors (list): sensors attached to the platform 
    """

    INTERNAL_PROPS = [
        'vessel'
        'pneumatic_controller',
        'sensors'
    ]
    
    PROP_TYPES = {
        'pneumatic_controller': str,
        'sensors': list,
    }

    def __init__(
        self,
        vessel,
        # Internal properties
        sensors: list = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [CWaitForStabilization(
            sensors=self.sensors,
            pneumatic_controller=self.pneumatic_controller)]
        
        return steps
