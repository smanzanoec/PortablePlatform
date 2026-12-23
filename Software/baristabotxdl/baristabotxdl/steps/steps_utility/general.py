"""
.. module:: steps_utility.general
    :platforms: Unix, Windows
    :synopsis: General utility XDL steps

"""

from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.steps.base_steps import AbstractStep, Step
from xdl.utils.prop_limits import TIME_PROP_LIMIT

# Relative
from baristabotxdl.constants import MONITORING_TIME_INTERVAL, WAITING_TIME_INTERVAL
from baristabotxdl.localisation import HUMAN_READABLE_STEPS
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import (
    CConfirm,
    CSetRecordingSpeed,
    CWait,
    CWaitUntil,
    SetSensor,
)
from baristabotxdl.utils.execution import get_sensors


class Confirm(ChemputerStep, AbstractStep):
    """Confirm for message before continue with operstion.

    Args:
        msg (str): msg to input
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    DEFAULT_PROPS = {
        "wait_recording_speed": 2000,
        "after_recording_speed": 14,
    }

    PROP_TYPES = {
        "msg": str,
        "sensors": list[str],
        "wait_recording_speed": int,
        "after_recording_speed": int,
    }

    def __init__(
        self,
        msg: str,
        sensors: Optional[list[str]] = None,
        wait_recording_speed: Optional[int] = "default",
        after_recording_speed: Optional[int] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain all sensors
        if not self.sensors:
            self.sensors = get_sensors(graph)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []

        if self.sensors:
            # Sleep all sensors
            for sensor in self.sensors:
                steps.append(
                    SetSensor(sensor=sensor, reading_interval=WAITING_TIME_INTERVAL)
                )

            # Confirm message with video recording
            steps.extend(
                [
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CConfirm(self.msg),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
            )

            # Restart all sensors
            for sensor in self.sensors:
                steps.append(
                    SetSensor(
                        sensor=sensor,
                        reading_interval=MONITORING_TIME_INTERVAL,
                    )
                )

            return steps

        else:
            steps.extend(
                [
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CConfirm(self.msg),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
            )
            return steps


class Wait(ChemputerStep, AbstractStep):
    """Wait for given time.

    Args:
        time (int): Time in seconds
        wait_recording_speed (int): Recording speed during wait (faster) ~2000
        after_recording_speed (int): Recording speed after wait (slower) ~14
    """

    DEFAULT_PROPS = {
        "wait_recording_speed": 2000,
        "after_recording_speed": 14,
    }

    PROP_TYPES = {
        "time": float,
        "sensors": list[str],
        "sleep_sensors": bool,
        "wait_recording_speed": int,
        "after_recording_speed": int,
    }

    PROP_LIMITS = {
        "time": TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        time: float,
        sensors: Optional[list[str]] = None,
        sleep_sensors: Optional[bool] = True,
        wait_recording_speed: Optional[int] = "default",
        after_recording_speed: Optional[int] = "default",
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        if self.time <= 300:
            self.sleep_sensors = False

        # Obtain all sensors
        if self.sensors is None:
            self.sensors = get_sensors(graph)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if not self.sleep_sensors:
            return [
                CSetRecordingSpeed(self.wait_recording_speed),
                CWait(self.time),
                CSetRecordingSpeed(self.after_recording_speed),
            ]
        else:
            steps = []
            # Sleep all sensors if available
            if self.sensors:
                for sensor in self.sensors:
                    steps.append(
                        SetSensor(
                            sensor=sensor,
                            reading_interval=WAITING_TIME_INTERVAL,
                        )
                    )
            # Normal steps
            steps.extend(
                [
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CWait(self.time),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
            )

            # Restart all sensors
            if self.sensors:
                for sensor in self.sensors:
                    steps.append(
                        SetSensor(
                            sensor=sensor,
                            reading_interval=MONITORING_TIME_INTERVAL,
                        )
                    )
            return steps


class WaitUntil(ChemputerStep, AbstractStep):
    """Waits until a specified start time has been reached. This command
    will immediately reply with an estimate of when the waiting will be
    finished, and also give regular updates indicating that it is still
    alive.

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
        "second": 0,  # seconds
        "minute": 0,  # minutes
        "day": 0,  # days
        "month": 0,  # month
        "year": 0,  # year
        "wait_recording_speed": 2000,
        "after_recording_speed": 14,
    }

    PROP_TYPES = {
        "hour": int,
        "minute": int,
        "second": float,
        "day": int,
        "month": int,
        "year": int,
        "wait_recording_speed": int,
        "after_recording_speed": int,
        "sensors": list[str],
    }

    def __init__(
        self,
        hour: int,
        second: Optional[float] = "default",
        minute: Optional[int] = "default",
        day: Optional[int] = "default",
        month: Optional[int] = "default",
        year: Optional[int] = "default",
        wait_recording_speed: Optional[int] = "default",
        after_recording_speed: Optional[int] = "default",
        sensors: Optional[list[str]] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain all sensors
        if self.sensors is None:
            self.sensors = get_sensors(graph)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = []

        if not self.sensors:
            # Confirm message with video recording
            steps.extend(
                [
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CWaitUntil(
                        hour=self.hour,
                        minute=self.minute,
                        second=self.second,
                        day=self.day,
                        month=self.month,
                        year=self.year,
                    ),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
            )
            return steps
        else:
            # Sleep all sensors
            for sensor in self.sensors:
                steps.append(
                    SetSensor(sensor=sensor, reading_interval=WAITING_TIME_INTERVAL)
                )

            # Confirm message with video recording
            steps.extend(
                [
                    CSetRecordingSpeed(self.wait_recording_speed),
                    CWaitUntil(
                        hour=self.hour,
                        minute=self.minute,
                        second=self.second,
                        day=self.day,
                        month=self.month,
                        year=self.year,
                    ),
                    CSetRecordingSpeed(self.after_recording_speed),
                ]
            )

            # Restart all sensors
            for sensor in self.sensors:
                steps.append(
                    SetSensor(
                        sensor=sensor,
                        reading_interval=MONITORING_TIME_INTERVAL,
                    )
                )

            return steps

    def human_readable(self, language: str = "en") -> str:
        """Get the human-readbale text for the step, based on
        localisation.

        Args:
            language (str, optional): Localisation language. Defaults to 'en'.

        Returns:
            str: HUman-readable text for the step
        """
        for step in self.steps:
            if step.name == "CWaitUntil":
                index = self.steps.index(step)

        props = self.formatted_properties()
        if self.sensors:
            props.update({"target_datetime": self.steps[index].get_target_datetime()})
        else:
            props.update({"target_datetime": self.steps[1].get_target_datetime()})
        return HUMAN_READABLE_STEPS["WaitUntil"][language].format(**props)
