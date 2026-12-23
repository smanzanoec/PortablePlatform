"""Tools for background sensor reading."""

import random
import time
from typing import Callable


def simulation_sensor_read(device):
    """Provide placeholder sensor reading for testing purposes."""
    time.sleep(1)
    return random.SystemRandom().random() * 100


#: Functions to use when taking sensor readings from devices
#: And the corresponding readings names
sensors_read_functions: dict[str, dict[str, Callable]] = {
    "ConductivitySensor": {
        "conductivity_combined": lambda device: device.take_reading_combined(),
    },
    "RCTDigitalHotplate": {
        "temperature": lambda device: device.get_temperature(sensor=0),
    },
    "RETControlViscHotplate": {
        "temperature": lambda device: device.get_temperature(sensor=1),
        "pH": lambda device: float(device.get_ph()),
    },
    "PolarBearPlus": {
        "temperature_master": lambda device: device.get_temperature(sensor=3),
    },
    "BME280Sensor": {
        "pressure": lambda device: device.take_pressure_reading(),
    },
    "SA89BSDSensor": {
        "pressure": lambda device: device.take_pressure_reading(),
    },
    "MPM281PTSensor": {
        "pressure": lambda device: device.take_pressure_reading(),
    },
    "MCP9600Thermocouple": {
        "temperature": lambda device: device.take_thermocouple_reading(),
    },
    "RGBSensor": {
        "red": lambda device: device.get_rgbc()["red"],
        "green": lambda device: device.get_rgbc()["green"],
        "blue": lambda device: device.get_rgbc()["blue"],
        "clear": lambda device: device.get_rgbc()["clear"],
    },
    "RTDSensor": {
        "temperature": lambda device: device.get_temperature(),
    },
    "BubbleSensor": {
        "bubbles": lambda device: device.take_reading(),
    },
}
