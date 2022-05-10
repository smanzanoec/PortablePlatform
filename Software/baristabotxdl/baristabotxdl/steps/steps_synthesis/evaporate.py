from baristabotxdl.steps.steps_base.pneumatic_controller import CWaitForStabilization
from baristabotxdl.steps.steps_base.general import CConfirm
from typing import Optional, List, Dict, Any
from xdl.steps.base_steps import Step, AbstractStep
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    PropLimit
)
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
    WaitForStabilization,
)
from ..steps_base import (
    CSwitchVacuum,
    CEvaporate, 
    CSwitchArgon,
    CIntervalReading,
    CPulse,
    CSetRecordingSpeed 
)
from ...utils.prop_limits import (
    PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    PORT_PROP_LIMIT
)
from ...constants import (
    MONITORING_TIME_INTERVAL,
    TRANSFER_TIME_INTERVAL,
    WAITING_TIME_INTERVAL
)
from xdl.utils.graph import undirected_neighbors
from ...utils.execution import (
    get_pneumatic_controller,
    get_reactionware_tree,
    get_sensors_ports,
    get_trap_waste,
    get_waste_vessel
)
from ..steps_base import CMove

class Evaporate(ChemputerStep, AbstractStep):
    """Evaporate contents of given cartrdige at given temp for
    given time.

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
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
        'time': '2 hrs',
        'temp': '25°C',
        'rotation_speed': '300 RPM',
        'pulse_time': '4 seconds',
        'sleep_time': '6 seconds'
    }

    PROP_TYPES = {
        'wait_recording_speed': int,
        'after_recording_speed': int,
        'temp': float,
        'time': float,
        'solvent': str,
        'mode': str,
        'rotavap_name': str,
        'port': str,
        'rotation_speed': float,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
        'sensors':list,
        "trap": str,
        "waste_vessel": str,
        'prior_modules': List[str],
        'foward_modules': List[str],
        'pulse_time': float,
        'sleep_time': float
    }

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'solvent',
        'sensors',
        "trap",
        "waste_vessel",
        'prior_modules',
        'foward_modules',
        'pulse_time',
        'sleep_time'
    ]

    PROP_LIMITS = {
        'temp': TEMP_PROP_LIMIT,
        'time': TIME_PROP_LIMIT,
        'mode': PropLimit(
            r'(manual|auto|pulse|closed)',
            hint='Expecting one of "manual","auto","pulse", or "closed"',
            default='manual',
        ),
        'port': PORT_PROP_LIMIT,
        'pneumatic_controller_port': PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT,
    }

    def __init__(
        self,
        rotavap_name: str,
        solvent: str = None,
        temp: float = 25,
        port: Optional[str] = None, 
        time: Optional[float] = 'default',
        mode: Optional[str] = 'manual',
        rotation_speed: Optional[float] = 'default',

        # Internal properties
        prior_modules: List[str] = None,
        foward_modules: List[str] = None, 
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        trap: str = None,
        waste_vessel: str = None,
        sensors:list = None,
        pulse_time: Optional[float] = 'default',
        sleep_time: Optional[float] = 'default',
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        **kwargs
    )-> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
         # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.rotavap_name, self.port)
        
         # Obtain sensors locations if not defined
        if not self.sensors:
            self.sensors = get_sensors_ports(graph)
        
         # Obtain the trap vessel if not defined
        if not self.trap:
            self.trap, _ = get_trap_waste(graph)
        
        # Obtain the waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_waste_vessel(
                graph, self.trap)

        # Obtain all ports from reactionare
        if not self.prior_modules:
            self.prior_modules, _, self.foward_modules, _ =\
            get_reactionware_tree(graph, self.rotavap_name)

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
            substeps = [
                # Start heating
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True)]
                
            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))
            
            # Turn on vacuum on correct port
            substeps.append(
                ApplyVacuum(
                        vessel=self.rotavap_name,
                        time=self.time))
            
            # Turn on inert gas input on all previous modules
            for module in reversed(self.prior_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))
            
            substeps.extend([
                # Stop stirring
                StopStir(
                        vessel=self.rotavap_name), 
                
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name),
                
                #TODO set up correct variables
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
                CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=MONITORING_TIME_INTERVAL),
                
                # # Safety net for arbidol
                # CConfirm(msg='evaporated?')
            ]
        )
            return substeps
        # First module in the monolith
        else:
            return [
                # Start heating
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True,
                ),
                # Turn on vacuum pump on the given cartrigde
                ApplyVacuum(
                    vessel=self.rotavap_name,
                    time=self.time,
                ),
                # Stop stirring
                StopStir(
                    vessel=self.rotavap_name,
                ), 
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name
                ),
                #TODO set up correct variables
                CMove(
                    from_vessel=self.trap,
                    to_vessel=self.waste_vessel,
                    volume="12.5",
                    repeats="2",
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40,
                )
            ]

    def get_auto_steps(self) -> List[Step]:
        """Get steps for automatic evaporation

        Returns:
            List[Step]: Steps to execute
        """
        # If sensors are defined, return evaporation steps 
        if self.sensors:
            steps = [
                # Start heating.
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True,
                ),
                # Change pressure reading time
                CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=WAITING_TIME_INTERVAL
                ),
                # Turn on vacuum pump
                SwitchVacuum(vessel=self.rotavap_name),

                # Wait for slopes changes in pressure profile.
                CEvaporate(
                    solvent = self.solvent,
                    pneumatic_controller = self.pneumatic_controller,
                    sensors = self.sensors,
                ),
                # Stop evaporation.
                SwitchArgon(vessel=self.rotavap_name),
                
                # Stop stirring
                StopStir(
                    vessel=self.rotavap_name,
                ), 
                # Stop heating.
                StopHeatChill(
                    vessel=self.rotavap_name
                ),
                # Empty vacuum trap.
                CMove(
                    from_vessel=self.trap,
                    to_vessel=self.waste_vessel,
                    volume="20 mL",
                    aspiration_speed=40,
                    move_speed=40,
                    dispense_speed=40,
            )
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
            substeps = [
                # Start heating
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True)]
                
            # Turn off inert gas input on all previous modules
            for module in self.prior_modules:
                substeps.append(
                    SwitchEmpty(vessel=module))

            # Pulse transfer
            substeps.extend([
                CPulse(
                    manifold=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    time=self.time,
                    pulse_time=self.pulse_time,
                    sleep_time=self.sleep_time),
            ])
            
            # Turn on inert gas input on all previous modules
            for module in reversed(self.prior_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))
            
            # Stop everything else
            substeps.extend([
                # Stopr stirring
                StopStir(
                        vessel=self.rotavap_name), 
                
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name),
                
                #TODO set up correct variables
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
                CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=MONITORING_TIME_INTERVAL),
                
                # Safety net for arbidol
                # Confirm(msg='evaporated?')
            ]
        )
            return substeps
        # First module in the monolith
        else:
            # Start heating
            substeps = [
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True)]

            # Pulse sequence
            substeps.extend([
                CSetRecordingSpeed(self.wait_recording_speed),
                CPulse(
                    manifold=self.pneumatic_controller,
                    port=self.pneumatic_controller_port,
                    time=self.time,
                    pulse_time=self.pulse_time,
                    sleep_time=self.sleep_time),
                CSetRecordingSpeed(self.after_recording_speed),
            ])
            
            substeps.extend([
                # Stop stirring
                StopStir(
                    vessel=self.rotavap_name,
                ), 
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name
                ),
                #TODO set up correct variables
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
                    vessel=self.rotavap_name,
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
                        vessel=self.rotavap_name,
                        time=self.time))
            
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
                StopStir(
                        vessel=self.rotavap_name), 
                
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name),
                
                #TODO set up correct variables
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
                CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=MONITORING_TIME_INTERVAL),
                
                # Safety net for arbidol
                # Confirm(msg='evaporated?')
            ]
        )
            return substeps
        
        # First module in the monolith
        elif self.foward_modules:
            # Start heating
            substeps = [
                HeatChillToTemp(
                    vessel=self.rotavap_name,
                    temp=self.temp,
                    stir=True)]

            # Turn off inert gas input on all foward modules
            for module in self.foward_modules:
                substeps.append(SwitchEmpty(vessel=module))
            
            # Turn on vacuum on correct port
            substeps.extend([
                SwitchVacuum(vessel=self.rotavap_name),
                Wait(time=self.time)])
            
            # Turn on inert gas input on all foward modules
            for module in reversed(self.foward_modules):
                substeps.append(
                    SwitchEmpty(
                        vessel=module,
                        on=False))
            
            substeps.extend([
                # Turn on inert gas
                SwitchArgon(vessel=self.rotavap_name),

                # Stop stirring
                StopStir(
                    vessel=self.rotavap_name,
                ), 
                # Stop heating
                StopHeatChill(
                    vessel=self.rotavap_name
                ),
                #TODO set up correct variables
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
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        # Temp is defined and above 25, require heat chill
        heatchill = True if self.temp and self.temp > 25 else False
        
        temps = []
        if self.temp:
            temps = [self.temp]
        return {
            'rotavap_name': {
                'heatchill': heatchill,
                'temp': temps,
            }
        }
