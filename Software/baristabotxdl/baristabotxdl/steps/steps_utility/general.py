"""
.. module:: steps_utility.general
    :platforms: Unix, Windows
    :synopsis: General utility XDL steps

"""
from typing import Optional, List, Dict
from xdl.steps.base_steps import AbstractStep, Step
from ..base_step import ChemputerStep

from ..steps_base import (
    CSetRecordingSpeed,
    CWait,
    CWaitUntil,
    CPulse,
    CConfirm,
    CIntervalReading,
    CSwitchEmpty)

from ...constants import (
    MONITORING_TIME_INTERVAL,
    TRANSFER_TIME_INTERVAL,
    WAITING_TIME_INTERVAL)

from ...localisation import HUMAN_READABLE_STEPS
from xdl.utils.prop_limits import TIME_PROP_LIMIT
from ...utils.execution import (
    get_pneumatic_controller,
    get_sensors_ports)


class Confirm(ChemputerStep, AbstractStep):
    """Confirm for message before continue with operstion.

    Args:
        msg (str): msg to input
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    DEFAULT_PROPS = {
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
        'pneumatic_controller': None
    }

    PROP_TYPES = {
        'msg': str,
        'wait_recording_speed': int,
        'after_recording_speed': int,
        'pneumatic_controller': str
    }

    def __init__(
        self,
        msg: str,
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        pneumatic_controller: Optional[str] = 'default',
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if not self.pneumatic_controller:
            self.pneumatic_controller, _ =\
                get_pneumatic_controller(graph)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=WAITING_TIME_INTERVAL),
            CSetRecordingSpeed(self.wait_recording_speed),
            CConfirm(self.msg),
            CSetRecordingSpeed(self.after_recording_speed),
            CIntervalReading(
                    pneumatic_controller=self.pneumatic_controller,
                    interval=MONITORING_TIME_INTERVAL)
        ]
class Wait(ChemputerStep, AbstractStep):
    """Wait for given time.

    Args:
        time (int): Time in seconds
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    DEFAULT_PROPS = {
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
        'closed': False
    }

    PROP_TYPES = {
        'vessel': str,
        'time': float,
        'wait_recording_speed': int,
        'after_recording_speed': int,
        'pneumatic_controller': str,
        'pneumatic_controller_port': int,
        'port': int,
        'closed': bool
    }

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        time: float,
        vessel: Optional[str] = None,
        closed: Optional[bool] = 'default',
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        pneumatic_controller: str = None,
        pneumatic_controller_port: int = None,
        port: int = None,
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: Dict):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (Dict): Chemputer Graph to check
        """
        if self.vessel:
            if not self.pneumatic_controller:
                self.pneumatic_controller, self.pneumatic_controller_port =\
                    get_pneumatic_controller(graph, self.vessel, self.port)

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if not self.vessel or self.time <120:
            if self.closed:
                steps=[
                    CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port),
                    CWait(self.time),
                    CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                        on=False),
                    ]
                
                return steps
            else:
                return [CWait(self.time)]
       
        else:
            if self.closed:
                steps = [
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=WAITING_TIME_INTERVAL),
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port),
                    CWait(self.time),
                    CSwitchEmpty(
                        pneumatic_controller=self.pneumatic_controller,
                        port=self.pneumatic_controller_port,
                        on=False),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
                
                return steps

            else:
                return [
                    CIntervalReading(
                        pneumatic_controller=self.pneumatic_controller,
                        interval=WAITING_TIME_INTERVAL),
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CWait(self.time),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]

class WaitUntil(ChemputerStep, AbstractStep):
    """Waits until a specified start time has been reached. This command will
    immediately reply with an estimate of when the waiting will be finished,
    and also give regular updates indicating that it is still alive.

    Args:
        second (float): Optional. Start time in seconds
        minute (float): Optional. Start time in minutes
        day (float): Optional. Specific day of start time
        month (float): Optional. Specific month of start time
        year (float): Optional. Specific year of start time
        hour (float): Specific hour of start time
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """
    DEFAULT_PROPS = {
        'second': 0,  # seconds
        'minute': 0,  # minutes
        'day': 0,  # days
        'month': 0,  # month
        'year': 0,  # year
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
    }

    PROP_TYPES = {
        'hour': int,
        'minute': int,
        'second': float,
        'day': int,
        'month': int,
        'year': int,
        'wait_recording_speed': int,
        'after_recording_speed': int
    }

    def __init__(
        self,
        hour: int,
        second: Optional[float] = 'default',
        minute: Optional[int] = 'default',
        day: Optional[int] = 'default',
        month: Optional[int] = 'default',
        year: Optional[int] = 'default',
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        **kwargs
    ) -> None:
        super().__init__(locals())

    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CSetRecordingSpeed(self.wait_recording_speed),
            # CIntervalReading(interval=WAITING_TIME_INTERVAL),
            CWaitUntil(
                hour=self.hour,
                minute=self.minute,
                second=self.second,
                day=self.day,
                month=self.month,
                year=self.year,
            ),
            # CIntervalReading(interval=MONITORING_TIME_INTERVAL),
            CSetRecordingSpeed(self.after_recording_speed),
        ]

    def human_readable(self, language: str = 'en') -> str:
        """Get the human-readbale text for the step, based on localisation

        Args:
            language (str, optional): Localisation language. Defaults to 'en'.

        Returns:
            str: HUman-readable text for the step
        """
        props = self.formatted_properties()
        props.update({
            'target_datetime': self.steps[1].get_target_datetime()})
        return HUMAN_READABLE_STEPS['WaitUntil'][language].format(
            **props)

class WaitWhilePulse(ChemputerStep, AbstractStep):
    """Wait for given time.

    Args:
        time (int): Time in seconds
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port'
    ]

    DEFAULT_PROPS = {
        'wait_recording_speed': 2000,
        'after_recording_speed': 14,
    }

    PROP_TYPES = {
        'vessel': str,
        'time': float,
        'pulse_time': float,
        'sleep_time': float,
        'wait_recording_speed': int,
        'after_recording_speed': int,
        'pneumatic_controller': str,
        'pneumatic_controller_port': int
    }

    PROP_LIMITS = {
        'time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        vessel: str,
        time: float,
        pulse_time: float,
        sleep_time: float,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        wait_recording_speed: Optional[int] = 'default',
        after_recording_speed: Optional[int] = 'default',
        **kwargs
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
        return [
            CSetRecordingSpeed(self.wait_recording_speed),
            CPulse(
                manifold=self.pneumatic_controller,
                port=self.pneumatic_controller_port,
                time=self.time,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time),
            CSetRecordingSpeed(self.after_recording_speed),
        ]