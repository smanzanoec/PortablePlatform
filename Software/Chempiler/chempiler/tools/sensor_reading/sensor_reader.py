""" Support class for sensor readings. """

import csv
import logging
import os
import sys
import threading
import time
from typing import Any, Callable

from ..errors import ChempilerDoubleStartSensorThreadError

STANDARD_DELIMITER = ","
# Max number of errors encountered, before stop the reading thread
MAX_ERROR_COUNT = 10


class SensorReader:
    """Helper class to handle sensor readings."""

    def __init__(
        self,
        sensor_name: str,
        sensor_object: Any,
        sensor_object_lock: threading.Lock,
        reading_functions: dict[str, Callable],
        logger: logging.Logger,
        file_path: str,
        simulation: bool,
    ) -> None:
        """Reader constructor method

        Args:
            sensor_name (str): Sensor name on the graph. Will be used as a
                filename to store the sensor readings.
            sensor_obj (Any): Actual sensor object.
            sensor_object_lock (threading.Lock): A lock for thread-safe access
                to the sensor object within the chempiler environment.
            reading_functions (Dict[str, Callable]): Function to get the reading
                of the sensor object and the name of the corresponding reading.
            logger (logging.Logger): A logger object to log the events.
            file_path (str): Path to store the readings file.
            simulation (bool): If running in simulation mode
        """

        self.sensor_name = sensor_name
        self.sensor_object = sensor_object
        self.sensor_object_lock = sensor_object_lock
        self.reading_functions = reading_functions
        self.readings_file = file_path
        self.simulation = simulation

        # Loggers
        self.chempiler_logger = logger
        self.sensor_logger = self.sensor_object.logger
        # Patch to avoid Arduino hanging
        if hasattr(self.sensor_object, "_read_thread"):
            self.sensor_object._read_thread.start()

        # Constants
        # Read every X seconds
        self.read_interval: int = 1.0
        # Save every Y datapoints
        self.save_interval: int = 1.0
        # Initialize start time for sensors
        self.start_time = time.time()

        # Flags
        self._continue_readings_flag: threading.Event = threading.Event()
        self._stop_readings_flag: threading.Event = threading.Event()

        # Main thread placeholder
        self._reading_thread: threading.Thread = None

        # Additional initializers
        self._initialize_readings()
        self._initialize_readings_file()

        # Errors catcher
        self.errors = []

    def _initialize_readings(self) -> None:
        """Initialize attributes for each reading of the sensor."""

        # Reading will be available as self.reading = [values]
        for reading in self.reading_functions:
            setattr(self, reading, [])
        # Additionally initialize time placeholder
        self.time = []

    def _initialize_readings_file(self) -> None:
        """Initializes readings file.

        Creates one, if not exists, and write a header.
        """

        header = ["time"] + list(self.reading_functions)

        if not self.simulation:
            if not os.path.isfile(self.readings_file):
                with open(self.readings_file, "a", newline="") as fobj:
                    writer = csv.writer(fobj, delimiter=STANDARD_DELIMITER)
                    writer.writerow(header)

    def record_readings(self) -> None:
        """Record the reading of the sensor device."""

        for reading in self.reading_functions:
            error_tb = None
            # Acquiring lock
            self.sensor_object_lock.acquire()
            # Calling the read function
            try:
                current_reading = self.reading_functions[reading](self.sensor_object)
            # TODO Catch device specific exceptions
            except Exception:  # pylint: disable=broad-except
                # Gathering the exception info
                # "error_tb" will be a list of
                # [Exception value, Traceback]
                _, *error_tb = sys.exc_info()
                self.chempiler_logger.exception(
                    f"Exception in {self.sensor_name} sensor reader"
                )
                # To allow comparison with floats
                current_reading = float("nan")

            # Appending
            self[reading].append(current_reading)
            # Releasing lock
            self.sensor_object_lock.release()

        # Counting exceptions only once per reading sequence
        if error_tb is not None:
            self.errors.append(error_tb)

        # Updating the time when all readings are recorded
        seconds = round((time.time() - self.start_time), 2)
        self.time.append(seconds)

    def dump_to_file(self, n_last_records: int = 3) -> None:
        """Dump the readings to file.

        Args:
            n_last_recordings (int): Number of last recording to write to file.
        """

        if not self.simulation:
            try:
                with open(self.readings_file, "a", newline="") as readings_file:
                    writer = csv.writer(readings_file, delimiter=STANDARD_DELIMITER)
                    # Building record rows, taking only n last records
                    for idx in range(-n_last_records, 0):
                        record = [
                            self[reading][idx]
                            for reading in ["time"] + list(self.reading_functions)
                        ]
                        writer.writerow(record)

            except PermissionError:
                self.chempiler_logger.warn(
                    f"Cannot access readings file for\
{self.sensor_name}, skipping data recording"
                )

    def _record_reading_handler(self) -> None:
        """Method to handle reading record in background thread."""

        counter = 0

        while True:
            last_interval = self.read_interval
            if self.read_interval >= 1:
                # Sleep for time_interval
                for _ in range(int(self.read_interval)):
                    # If the variable hasn't change, continue sleeping
                    if last_interval == self.read_interval:
                        # Sleep for 1 second before hecking again
                        time.sleep(1)
                    # If variable changed, break the loop and start
                    # reading pressure with new time_interval
                    else:
                        break
            else:
                time.sleep(self.read_interval)

            # Waiting if paused
            self._continue_readings_flag.wait()

            # Breaking if requested to stop
            if self._stop_readings_flag.is_set():
                self.dump_to_file(n_last_records=1)
                break

            # Check for maximum number of errors in readings
            if len(self.errors) >= MAX_ERROR_COUNT:
                self.sensor_logger.error(
                    f"Too many errors ({len(self.errors)}) \
for reading {self.sensor_name}, stopping corresponding reading thread."
                )
                self.dump_to_file(n_last_records=counter)
                break

            # Record readings
            self.record_readings()

            # Dump to file if needed
            self.dump_to_file(n_last_records=1)

    def start(self) -> None:
        """Start the background reading thread for a device."""

        self.chempiler_logger.info(
            f"Starting background reading thread for {self.sensor_name}"
        )

        if self._reading_thread is not None and self._reading_thread.is_alive():
            raise ChempilerDoubleStartSensorThreadError

        self._reading_thread = threading.Thread(
            name=f"Background recording thread for {self.sensor_name}",
            target=self._record_reading_handler,
        )

        self._continue_readings_flag.set()
        self._stop_readings_flag.clear()
        self._reading_thread.start()

    def pause(self) -> None:
        """Pause the background reading thread."""

        self.chempiler_logger.info(
            f"Sensor reading thread for {self.sensor_name} paused"
        )
        self._continue_readings_flag.clear()

    def resume(self) -> None:
        """Resume the background reading thread."""

        self.chempiler_logger.info(
            f"Resuming sensor reading thread for {self.sensor_name}"
        )
        self._continue_readings_flag.set()

    def stop(self) -> None:
        """Stop the background readings thread."""

        self.chempiler_logger.info(
            f"Sensor reading thread for {self.sensor_name} stopped"
        )

        if self._reading_thread is None:
            self.chempiler_logger.info(f"No sensor started for {self.sensor_name}")

        else:
            # Make sure thread is released from pause
            self._continue_readings_flag.set()

            self._stop_readings_flag.set()
            self._reading_thread.join()

            # Updating placeholder
            self._reading_thread = None

    def change_reading_interval(self, new_interval: int) -> None:
        """Change reading interval."""

        self.chempiler_logger.info(
            f"Changed reading interval for \
{self.sensor_name} reading thread to {new_interval}"
        )

        self.read_interval = new_interval

    # Magic method for easy access of the readings
    def __getitem__(self, reading: str) -> list:
        """Returns the reading for the current sensor object.

        Args:
            reading (str): Reading name.

        Returns:
            List: List of readings.
        """

        return getattr(self, reading)
