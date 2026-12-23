import logging
import time

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)

cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commandbme280/demo.json"
)

for _i in range(10):
    P = cmdMng.bme280.get_pressure()
    T = cmdMng.bme280.get_temperature()
    H = cmdMng.bme280.get_humidity()
    print("###")
    print(f"Pressure = {P} Pascals")
    print(f"Temperature = {T} ºC")
    print(f"Humidity = {H}%")
    time.sleep(1)
