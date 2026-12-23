# External
from typing import Optional, List, Dict, Any
from networkx.classes.multidigraph import MultiDiGraph

# XDL
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractEvaporateStep
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    PRESSURE_PROP_LIMIT,
    ROTATION_SPEED_PROP_LIMIT,
    PropLimit)
from xdl.constants import VESSEL_PROP_TYPE

# Relative
from ..base_step import ChemputerStep
from ..steps_utility import (
    HeatChillToTemp,
    Wait,
    StopStir,
    StopHeatChill,
    ApplyVacuum,
    SwitchVacuum,
    SwitchArgon,
    SwitchEmpty,
    SetSensor,
    WaitForEvaporation,
    Pulse)
from ..steps_base import (
    CSetRecordingSpeed,
    CMove,
    CSwitchVacuum,
    CWait,
    CSwitchPump)
from ...utils.prop_limits import PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT
from ...constants import (
    MONITORING_TIME_INTERVAL,
    EVAPORATE_TIME_INTERVAL)

from ...utils.execution import (
    get_pneumatic_controller,
    get_reactionware_tree,
    get_trap_waste,
    get_waste_vessel)
class Evaporate(ChemputerStep, AbstractEvaporateStep):
    """Evaporate contents of given cartrdige at given temp for given
    time.

    Args:
        temp (float): Temperature to set rotavap water bath to in °C.
        time (float): Time to rotavap for in seconds.
        stir_speed (float): Speed in RPM to rotate flask at.
        mode (str): 'manual' or 'auto'. If 'manual', given time/temp
            are used. If 'auto', pressure measurements are used. In this case
            time should still be given, but correspond to maximum time that if
            either is reached, the evaporation will stop.
    """

    DEFAULT_PROPS = {
        # Mandatory props
        'pressure': None,
        'time': '2 hrs',
        'temp': '25°C',
        'stir_speed': '500 RPM',
        'mode': 'manual',
        'sleep_time': '3.1 seconds',
        'pulse_time': '1.1 seconds',
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
        'stop_heatchill': True
    }

    PROP_TYPES = {
        # Mandatory props
        'vessel': VESSEL_PROP_TYPE,
        'pressure': float,
        'time': float,
        'temp': float,
        'stir_speed': float,
        'solvent': str,
        'mode': str,
        'pressure_sensor': str,
        "trap": str,
        "waste_vessel": str,
        'prior_modules': List[str],
        'foward_modules': List[str],
        'pulse_time': float,
        'sleep_time': float,
        'wait_recording_speed': int,
        'after_recording_speed': int,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'stop_heatchill': bool,
    }

    INTERNAL_PROPS = [
        'solvent',
        "trap",
        "waste_vessel",
        'pressure_sensor',
        'prior_modules',
        'foward_modules',
        'pulse_time',
        'sleep_time',
        'pneumatic_controller',
        'pneumatic_controller_port',
        'stop_heatchill'
    ]

    PROP_LIMITS = {
        # Mandatory
        'time': TIME_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'pressure': PRESSURE_PROP_LIMIT,
        'mode': PropLimit(
            enum=['manual', 'auto', 'purge', 'pulse', 'closed'],
            default='manual',
        ),
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,

        # Mandatory
        vessel: str,
        solvent: str = None,
        pressure: float = None,
        temp: float = 'default',
        time: Optional[float] = 'default',
        stir_speed: Optional[float] = 'default',

        # Internal properties
        mode: Optional[str] = 'default',
        prior_modules: List[str] = None,
        foward_modules: List[str] = None,
        pressure_sensor: str = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        trap: str = None,
        waste_vessel: str = None,
        pulse_time: Optional[float] = 'default',
        sleep_time: Optional[float] = 'default',
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        stop_heatchill: Optional[bool] = 'default',
        **kwargs
    ) -> None:

        super().__init__(locals())

        self._prior_ports = None

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel)

        if not self.pressure_sensor:
            for node in graph.nodes:
                if graph.nodes[node]['class'] == 'SA89BSDSensor':
                    self.pressure_sensor = node

        # Obtain the trap vessel if not defined
        if not self.trap:
            self.trap, _ = get_trap_waste(graph)

        # Obtain the waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_waste_vessel(
                graph, self.trap)

        # Obtain all ports from reactionare
        if not self.prior_modules:
            self.prior_modules, self._prior_ports, self.foward_modules, _ =\
                get_reactionware_tree(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        # Pulse evaporation
        if self.mode == "pulse":
            steps = self.get_pulse_steps()

        # Autoevaporation mode
        elif self.mode == "auto":
            steps = self.get_auto_steps()

        elif self.mode == "closed":
            steps = self.get_closed_steps()

        # Manual mode
        else:
            steps = self.get_default_steps()

        # Remove blanks
        steps = [step for step in steps if step is not None]

        return steps

    def get_default_steps(self) -> List[Step]:
        """Get the list of default steps to execute for this Step.

        Returns:
            List[Step]: Steps to execute
        """

        substeps = []

        # If cartridge is not first
        if self.prior_modules:
            for port in self._prior_ports:
                substeps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=port))
        substeps.append(
            CSwitchPump(
                pneumatic_controller=self.pneumatic_controller,
                on=False))
        substeps.append(
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=True,
                pulses=True))

        if self.prior_modules:
            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))

        # Pulse evaporation
        substeps.extend([
            Pulse(
                vessel=self.vessel,
                time=self.time * 0.6,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time),
        ])

        if self.prior_modules:
            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))
        
        if self.foward_modules:
            # Turn off inert gas input on all previous modules
            for module in self.foward_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))

                # Pull vacuum on chamber 1 for the evaporation period
        substeps.extend([
            SwitchVacuum(vessel=self.vessel),
            Wait(time=self.time * 0.4, vessel=self.vessel, sleep_sensors=False),
        ])

        # Admit N2 to chambers 2 and 3 first (vacuum stays on in chamber 1)
        if self.prior_modules:
            for module in reversed(self.prior_modules):
                substeps.append(SwitchEmpty(vessel=module, on=False))

        if self.foward_modules:
            for module in reversed(self.foward_modules):
                substeps.append(SwitchEmpty(vessel=module, on=False))

        # Chamber 1 last, with no waits in between
        substeps.append(SwitchArgon(vessel=self.vessel))

        # Stop stirring
        substeps.append(StopStir(vessel=self.vessel))

        # Check if stop heatchill is an option
        if self.stop_heatchill:
            substeps.append(StopHeatChill(vessel=self.vessel))

        substeps.extend([
            # TODO set up correct variables
            CMove(
                from_vessel=self.trap,
                to_vessel=self.waste_vessel,
                volume="12.5", # Max size of syringe
                repeats="2",
                aspiration_speed=40,
                move_speed=40,
                dispense_speed=40,
            ),
            # Back to normal reading
            SetSensor(
                sensor=self.pressure_sensor,
                interval=MONITORING_TIME_INTERVAL),
        ])

        return substeps

    def get_auto_steps(self) -> List[Step]:
        """Get steps for automatic evaporation.

        Returns:
            List[Step]: Steps to execute
        """
        # If sensors are defined, return evaporation steps
        if self.pressure_sensor:
            steps = [
                # Start heating.
                HeatChillToTemp(
                    vessel=self.vessel,
                    temp=self.temp,
                    stir=True),
                # Change pressure reading time
                SetSensor(
                    sensor=self.pressure_sensor,
                    reading_interval=EVAPORATE_TIME_INTERVAL),
                # Turn on vacuum pump
                SwitchVacuum(vessel=self.vessel),
                # Wait for slopes changes in pressure profile.
                WaitForEvaporation(solvent=self.solvent),
                # Stop evaporation.
                SwitchArgon(vessel=self.vessel),
                # Stop stirring
                StopStir(vessel=self.vessel),
                # Stop heating.
                StopHeatChill(vessel=self.vessel),
                # Empty vacuum trap.
                CMove(
                    from_vessel=self.trap,
                    to_vessel=self.waste_vessel,
                    volume="20 mL",
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40)
            ]

            return steps
        else:
            return []

    def get_pulse_steps(self) -> List[Step]:
        """Get the list of pulse evaporations.

        Returns:
            List[Step]: Steps to execute
        """
        substeps = []

        # If cartridge is not first
        if self.prior_modules:
            for port in self._prior_ports:
                substeps.append(
                    CSwitchVacuum(
                        pneumatic_controller=self.pneumatic_controller,
                        port=port))
        substeps.append(
            CSwitchPump(
                pneumatic_controller=self.pneumatic_controller,
                on=False))
        substeps.append(
            # Start heating
            HeatChillToTemp(
                vessel=self.vessel,
                temp=self.temp,
                stir=True))

        if self.prior_modules:
            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))

        # Pulse transfer
        substeps.extend([
            Pulse(
                vessel=self.vessel,
                time=self.time,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time),
        ])

        if self.prior_modules:
            # Turn on inert gas input on all previous modules
            for module in reversed(self.prior_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))

        # Stop stirring
        substeps.append(StopStir(vessel=self.vessel))

        # Check if stop heatchill is an option
        if self.stop_heatchill:
            substeps.append(StopHeatChill(vessel=self.vessel))

        substeps.extend([
            # TODO set up correct variables
            CMove(
                from_vessel=self.trap,
                to_vessel=self.waste_vessel,
                volume="12.5", # Max size of syringe
                repeats="2",
                aspiration_speed=40,
                move_speed=40,
                dispense_speed=40,
            ),
            # Back to normal reading
            SetSensor(
                sensor=self.pressure_sensor,
                interval=MONITORING_TIME_INTERVAL),
        ])

        return substeps

    def get_closed_steps(self) -> List[Step]:
        """Get steps for a closed system evaporation.

        Returns:
            List[Step]: Steps to execute
        """

        substeps = []

        # If cartridge is not first
        if self.prior_modules:
            substeps = [
                # Start heating
                HeatChillToTemp(
                    vessel=self.vessel,
                    temp=self.temp,
                    stir=True)]

            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(SwitchEmpty(vessel=module))

            # Turn off inert gas input on all foward modules
            for module in self.foward_modules:
                substeps.append(SwitchEmpty(vessel=module))

            # Turn on vacuum on correct port
            substeps.append(
                ApplyVacuum(
                    vessel=self.vessel,
                    time=self.time,
                    sleep_sensors=False))

            # Turn on inert gas input on all foward modules
            for module in reversed(self.foward_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))

            # Turn on inert gas input on all previous modules
            for module in reversed(self.prior_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))

            # Finish steps
            substeps.extend([
                # Turn on inert gas
                SwitchArgon(vessel=self.vessel),

                # Stopr stirring
                StopStir(vessel=self.vessel),

                # Stop heating
                StopHeatChill(vessel=self.vessel),

                # TODO set up correct variables
                CMove(
                    from_vessel=self.trap,
                    to_vessel=self.waste_vessel,
                    volume="12.5",
                    repeats="2",
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40,
                ),
                # Back to normal reading
                SetSensor(
                    sensor=self.pressure_sensor,
                    reading_interval=MONITORING_TIME_INTERVAL)])

            return substeps

        # First module in the monolith
        elif self.foward_modules:
            # Start heating
            substeps = [
                HeatChillToTemp(
                    vessel=self.vessel,
                    temp=self.temp,
                    stir=True)]

            # Turn off inert gas input on all foward modules
            for module in self.foward_modules:
                substeps.append(SwitchEmpty(vessel=module))

            # Turn on vacuum on correct port
            substeps.extend([
                SwitchVacuum(vessel=self.vessel),
                Wait(time=self.time)])

            # Turn on inert gas input on all foward modules
            for module in reversed(self.foward_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))

            substeps.extend([
                # Turn on inert gas
                SwitchArgon(vessel=self.vessel),
                # Stop stirring
                StopStir(vessel=self.vessel),
                # Stop heating
                StopHeatChill(vessel=self.vessel),
                # TODO set up correct variables
                CMove(
                    from_vessel=self.trap,
                    to_vessel=self.waste_vessel,
                    volume="12.5",
                    repeats="2",
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40)
            ])
            return substeps

        else:
            return []

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs.

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        # Temp is defined and above 25, require heat chill
        heatchill = True if self.temp and self.temp > 25 else False

        temps = []
        if self.temp:
            temps = [self.temp]
        return {
            'vessel': {
                'heatchill': heatchill,
                'temp': temps,
            }
        }
