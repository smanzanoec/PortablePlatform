from typing import Optional, List, Dict, Any

from xdl.steps.base_steps import AbstractStep, Step, AbstractDynamicStep
from ..base_step import ChemputerStep
from ...constants import (
    CHILLER_MIN_TEMP,
    CHILLER_MAX_TEMP,
    HEATER_MAX_TEMP,
)
from ..steps_base import (
    CSetRecordingSpeed,
    CChillerWaitForTemp,

    CStirrerSetTemp,
    CStirrerHeat,
    CStirrerWaitForTemp,
    CStopHeat,
    CGetTemperature
)

from .pneumatic_controller import StartCool, StopCool
from .general import Wait, Confirm
from .stirring import StopStir, StartStir

from xdl.constants import ROOM_TEMPERATURE
from xdl.utils.misc import SanityCheck
from ...localisation import HUMAN_READABLE_STEPS
from ...utils.execution import get_heater_chiller, get_vessel_type
from ...utils.prop_limits import VESSEL_TYPE_PROP_LIMIT, VESSEL_CLASS_PROP_LIMIT
from xdl.utils.prop_limits import TEMP_PROP_LIMIT, ROTATION_SPEED_PROP_LIMIT

def heater_chiller_sanity_checks(heater, chiller, temp):
    checks = []
    if not heater and chiller:
        for condition in [
            temp <= CHILLER_MAX_TEMP,
            temp >= CHILLER_MIN_TEMP
        ]:
            checks.append(
                SanityCheck(
                    condition=condition,
                    error_msg=f'{temp} is an invalid temperature for a\
 chiller.',
                )
            )

    if not chiller and heater:
        for condition in [
            temp >= 18,
            temp <= HEATER_MAX_TEMP
        ]:
            checks.append(
                SanityCheck(
                    condition=condition,
                    error_msg=f'{temp} is an invalid temperature for a heater.'
                )
            )

    checks.append(
        SanityCheck(
            condition=CHILLER_MIN_TEMP <= temp <= HEATER_MAX_TEMP,
            error_msg=f'{temp} is an invalid temperature for a heater or a\
 chiller.'
        )
    )
    return checks

class StartHeatChill(ChemputerStep, AbstractDynamicStep):
    """Start heating/chilling vessel to given temp and leave heater/chiller on.
    Don't wait to reach temp.

    Args:
        vessel (str): Vessel to heat/chill.
        temp (float): Temperature to heat/chill to in degrees C.
        vessel_type (str): Given internally. Used to know whether to use
            heater or chiller base steps. 'filter', 'rotavap' or 'reactor'
    """

    PROP_TYPES = {
        'vessel': str,
        'temp': float,
        'vessel_type': str,
        'heater': str,
        'chiller': str,
        'current_temp': float
    }

    PROP_LIMITS = {
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
        'current_temp': TEMP_PROP_LIMIT
    }

    def __init__(
        self,
        vessel: str,
        temp: float,
        vessel_type: Optional[str] = None,
        heater: Optional[str] = None,
        chiller: Optional[str] = None,
        current_temp: Optional[float] = None,
        **kwargs
    ) -> None:
        super().__init__(locals())
        self.done = False

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        # Obtain the heater and the chiller
        self.heater, self.chiller = get_heater_chiller(graph, self.vessel)
            
    def on_initial_temperature(self, reading):
        """Set self.current_temp"""
        self.current_temp = reading
        if isinstance(self.current_temp,float):
            self.done = True

    def on_start(self):
        """Read the current temperature"""

        return [
            CGetTemperature(
                vessel=self.vessel,
                on_reading=self.on_initial_temperature)
        ]

    def on_continue(self):
        """If done, just go to finish to add all final steps."""
        if self.done:
            return []
        else:
            return self.continue_options[self.continue_option]()

    def on_finish(self):
        """Depending on the current temperature, take a final action for the hotplate"""
        steps = []
        
        # If the current temperature is higher than the set temperature decide to cool or heat 
        if self.current_temp > self.temp:
            # If chiller can be used to cool down or let it cool down on its own
            if CHILLER_MIN_TEMP <= self.temp < CHILLER_MAX_TEMP:
                steps = self.get_chiller_steps(cooling_unit=True)
            elif CHILLER_MAX_TEMP <= self.temp <= HEATER_MAX_TEMP:
                steps = self.get_chiller_steps(cooling_unit=False)
            return steps
        # If the current temperature is lower than the set temperature -> heat, unless current temp
        # is lower than 0 
        elif self.current_temp < self.temp and self.temp > 5:
            steps = self.get_heater_steps()
            return steps
        elif self.current_temp < self.temp and self.current_temp < 5:
            steps = self.get_chiller_steps()
            return steps
        else:
            return []

    def get_chiller_steps(self, cooling_unit:bool=True) -> List[Step]:
        """Get steps to start the chiller

        Returns:
            List[Step]: Chiller steps
        """
        if cooling_unit:
            if self.current_temp > CHILLER_MAX_TEMP:
                if self.temp >= ROOM_TEMPERATURE:
                        return [
                        StirrerReturnToRT(vessel=self.vessel),
                        CStirrerSetTemp(vessel=self.vessel, temp=self.temp),
                        StartCool(vessel=self.vessel)]
                else:
                    return [
                        StirrerReturnToRT(vessel=self.vessel),
                        CStirrerSetTemp(vessel=self.vessel, temp=self.temp),
                        Confirm(msg='Is the cooling bath ready?'),
                        StartCool(vessel=self.vessel)]
            else:
                return [
                    CStirrerSetTemp(vessel=self.vessel, temp=self.temp),
                    Confirm(msg='Is the cooling bath ready?'),
                    StartCool(vessel=self.vessel)
                ]
        else:
            return [
                CStirrerSetTemp(vessel=self.vessel, temp=self.temp),
            ]

    def get_heater_steps(self) -> List[Step]:
        """Get steps to start the heater

        Returns:
            List[Step]: Heater steps
        """
        return [
            CStirrerSetTemp(vessel=self.vessel, temp=self.temp),
            CStirrerHeat(vessel=self.vessel),
        ]

    def get_simulation_steps(self) -> List[Step]:
        """Return all possible steps that can be executed.

        Returns:
            List[Step]: All possible steps that can be executed for use in
                simulation.
        """
        # Define all steps that can be executed during phase separation
        simulation_steps = (self.get_heater_steps())

        return simulation_steps
        
    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=(
                    self.heater
                    or self.chiller
                ),
                error_msg=f'Trying to heat/chill vessel "{self.vessel}" with\
 no heater or chiller attached.'
            )
        ] + heater_chiller_sanity_checks(self.heater, self.chiller, self.temp)

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
                'temp': [self.temp]
            }
        }

class HeatChillSetTemp(ChemputerStep, AbstractStep):
    """Set temp on heater/chiller.

    Args:
        vessel (str): Vessel to set temp.
        temp (float): Temperature to set in degrees C.
        vessel_type (str): Given internally. Used to know whether to use
            heater or chiller base steps. 'filter', 'rotavap' or 'reactor'
    """

    INTERNAL_PROPS = [
        'vessel_type',
        'heater',
        'chiller'
    ]

    PROP_TYPES = {
        'vessel': str,
        'temp': float,
        'vessel_type': str,
        'heater': str,
        'chiller': str
    }

    PROP_LIMITS = {
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
        'temp': TEMP_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        temp: float,
        vessel_type: Optional[str] = None,
        heater: Optional[str] = None,
        chiller: Optional[str] = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """

        # Obtain the heater and the chiller
        self.heater, self.chiller = get_heater_chiller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []
        if self.heater:
            steps.append(
                CStirrerSetTemp(vessel=self.vessel,
                                temp=self.temp),
            )
        return steps

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=self.steps
            )
        ] + heater_chiller_sanity_checks(self.heater, self.chiller, self.temp)

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
                'temp': [self.temp]
            }
        }

class HeatChillToTemp(ChemputerStep, AbstractStep):
    """Heat/Chill vessel to given temp.

    Args:
        vessel (str): Vessel to heat/chill.
        temp (float): Temperature to heat/chill to in degrees C.
        active (bool): If True, will actively heat/chill to the desired temp and
            leave heater/chiller on. If False, stop heating/chilling and wait
            for the temp to be reached.
        continue_heatchill (bool): If True, heating/chilling will be left on
            at end of step, even if active is False.
        stir (bool): If True, step will be stirred, otherwise False.
        stir_speed (float): Speed to stir at, only used if stir == True.
        vessel_type (str): Given internally. Used to know whether to use
            heater or chiller base steps. 'filter', 'rotavap' or 'reactor'
    """

    DEFAULT_PROPS = {
        'active': True,
        'continue_heatchill': True,
        'stir': True,
        'stir_speed': '200 RPM',
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
    }

    PROP_TYPES = {
        'vessel': str,
        'temp': float,
        'active': bool,
        'continue_heatchill': bool,
        'stir': bool,
        'stir_speed': float,
        'vessel_type': str,
        'wait_recording_speed': float,
        'after_recording_speed': float,
        'heater': str,
        'chiller': str
    }

    INTERNAL_PROPS = [
        'vessel_type',
        'heater',
        'chiller'
    ]

    PROP_LIMITS = {
        'temp': TEMP_PROP_LIMIT,
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        temp: float,
        active: bool = 'default',
        continue_heatchill: bool = 'default',
        stir: Optional[bool] = True,
        stir_speed: Optional[float] = 'default',
        vessel_type: Optional[str] = None,
        wait_recording_speed: Optional[float] = 'default',
        after_recording_speed: Optional[float] = 'default',
        heater: Optional[str] = None,
        chiller: Optional[str] = None,
        **kwargs
    ) -> None:
        super().__init__(locals())
        assert temp is not None

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        # Obtain the heater and the chiller
        self.heater, self.chiller = get_heater_chiller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []
        # Get intial steps
        steps = self.get_initial_heatchill_steps()
        # If temperature if higher than 18 use the heater
        if self.temp > CHILLER_MAX_TEMP and self.heater:
            steps += self.get_heater_steps()
        
        # If temperature if lower than 40 use chiller
        elif CHILLER_MIN_TEMP <= self.temp <= CHILLER_MAX_TEMP and self.chiller:
            steps += self.get_chiller_steps()

        steps += self.get_final_heatchill_steps()

        # Should be stirring, add StartStir step
        if self.stir:
            steps.insert(0, StartStir(vessel=self.vessel,
                                      vessel_type=self.vessel_type,
                                      stir_speed=self.stir_speed))
        # Shouldn't be stirring, add StopStir step
        else:
            steps.insert(0, StopStir(
                vessel=self.vessel, vessel_type=self.vessel_type))
        return steps

    def sanity_checks(self, graph: Dict) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (Dict): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return heater_chiller_sanity_checks(
            self.heater, self.chiller, self.temp)

    def get_chiller_steps(self) -> List[Step]:
        """Get chiller recording steps

        Returns:
            List[Step]: Chiller recording steps
        """
        if self.temp >= ROOM_TEMPERATURE:
            return [
                CSetRecordingSpeed(self.wait_recording_speed),
                CChillerWaitForTemp(vessel=self.vessel),
                StopCool(vessel=self.vessel),
                CSetRecordingSpeed(self.after_recording_speed),
                CStirrerHeat(vessel=self.vessel)
            ]
        else:
            return [
                CSetRecordingSpeed(self.wait_recording_speed),
                CChillerWaitForTemp(vessel=self.vessel),
                CSetRecordingSpeed(self.after_recording_speed),
            ]

    def get_heater_steps(self) -> List[Step]:
        """Get heater recording steps

        Returns:
            List[Steps]: Heater recording steps
        """
        return [
            CSetRecordingSpeed(self.wait_recording_speed),
            CStirrerWaitForTemp(vessel=self.vessel),
            CSetRecordingSpeed(self.after_recording_speed),
        ]

    def get_initial_heatchill_steps(self) -> List[Step]:
        """Get the initial steps for heatchill

        Returns:
            List[Step]: HeatChill steps
        """
        # Actively running, start heating/chilling
        if self.active:
            return [StartHeatChill(vessel=self.vessel, temp=self.temp)]
        # Not active, stop heating/chilling
        else:
            return [HeatChillSetTemp(vessel=self.vessel, temp=self.temp),
                    StopHeatChill(vessel=self.vessel)]

    def get_final_heatchill_steps(self) -> Optional[List[Step]]:
        """Get the final steps for heatchill

        Returns:
            Optional[List[Step]]: HeatChill steps, none if not needed
        """
        # Inactive heatchilling, need to switch on at end
        if self.continue_heatchill and not self.active:
            return [StartHeatChill(vessel=self.vessel, temp=self.temp)]

        # Active heatchilling, need to switch off at end
        elif not self.continue_heatchill and self.active:
            return [StopHeatChill(vessel=self.vessel)]

        # Inactive leaving off, or active leaving on.
        else:
            return []

    def human_readable(self, language: str = 'en') -> str:
        """Get the human-readbale text for the step, based on localisation

        Args:
            language (str, optional): Localisation language. Defaults to 'en'.

        Returns:
            str: HUman-readable text for the step
        """
        # English uses new conditional template human readable format
        if language == 'en':
            return super().human_readable(language=language)

        # Non english uses old basic template human readable format
        try:
            if self.stir:
                return HUMAN_READABLE_STEPS[
                    'HeatChillToTemp (stirring)'][language].format(
                        **self.formatted_properties())
            else:
                return HUMAN_READABLE_STEPS[
                    'HeatChillToTemp (not stirring)'][language].format(
                        **self.formatted_properties())
        except KeyError:
            return self.name

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
                'temp': [self.temp]
            }
        }
class StopHeatChill(ChemputerStep, AbstractStep):
    """Stop heater/chiller on given vessel..

    Args:
        vessel (str): Name of vessel attached to heater/chiller..
        vessel_type (str): Given internally. Used to know whether to use
            heater or chiller base steps. 'ChemputerFilter' or
            'ChemputerReactor'.
    """

    PROP_TYPES = {
        'vessel': str,
        'vessel_type': str,
        'heater': str,
        'chiller': str
    }

    INTERNAL_PROPS = [
        'vessel_type',
        'heater',
        'chiller'
    ]

    PROP_LIMITS = {
        'vessel_type': VESSEL_TYPE_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        vessel_type: Optional[str] = None,
        heater: str = None,
        chiller: str = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """

        # Obtain the heater and the chiller
        self.heater, self.chiller = get_heater_chiller(graph, self.vessel)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []
        if self.chiller:
            steps.append(StopCool(self.vessel))
        if self.heater:
            steps.append(CStopHeat(self.vessel))
        return steps

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
            }
        }
class HeatChillReturnToRT(ChemputerStep, AbstractStep):
    """Let heater/chiller return to room temperatre and then stop
    heating/chilling.

    Args:
        vessel (str): Vessel to attached to heater/chiller to return to room
            temperature.
        stir (bool): If True, step will be stirred, otherwise False.
        stir_speed (float): Speed to stir at, only used if stir == True.
        vessel_type (str): Given internally. Used to know whether to use
            heater or chiller base steps. 'ChemputerFilter' or
            'ChemputerReactor'.
    """

    DEFAULT_PROPS = {
        'stir': True,
        'stir_speed': '200 RPM',
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
    }

    INTERNAL_PROPS = [
        'vessel_type',
    ]

    PROP_TYPES = {
        'vessel': str,
        'stir': bool,
        'stir_speed': float,
        'wait_recording_speed': float,
        'after_recording_speed': float,
        'vessel_type': str
    }

    PROP_LIMITS = {
        'stir_speed': ROTATION_SPEED_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        stir: Optional[bool] = 'default',
        stir_speed: Optional[float] = 'default',
        wait_recording_speed: Optional[float] = 'default',
        after_recording_speed: Optional[float] = 'default',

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

        steps = [StirrerReturnToRT(vessel=self.vessel)]

        if self.stir:
            steps.insert(0, StartStir(vessel=self.vessel,
                                      vessel_type=self.vessel_type,
                                      stir_speed=self.stir_speed))
        else:
            steps.insert(0, StopStir(
                vessel=self.vessel, vessel_type=self.vessel_type))
        return steps

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'vessel': {
                'heatchill': True,
            }
        }

class StirrerReturnToRT(ChemputerStep, AbstractStep):

    DEFAULT_PROPS = {
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
    }

    PROP_TYPES = {
        'vessel': str,
        'wait_recording_speed': float,
        'after_recording_speed': float
    }

    def __init__(
        self,
        vessel: str,
        wait_recording_speed: Optional[float] = 'default',
        after_recording_speed: Optional[float] = 'default',
        **kwargs
    ):
        super().__init__(locals())

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CStirrerSetTemp(vessel=self.vessel, temp=CHILLER_MAX_TEMP),
            CStopHeat(vessel=self.vessel),
            CSetRecordingSpeed(self.wait_recording_speed),
            CStirrerWaitForTemp(vessel=self.vessel),
            CSetRecordingSpeed(self.after_recording_speed),
        ]