import logging
import time

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)

cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commandsht1x/demo.json"
)

for _i in range(10):
    F = cmdMng.sht15.get_fahrenheit()
    C = cmdMng.sht15.get_celsius()
    H = cmdMng.sht15.get_humidity()
    print("###")
    print(f"Temperature = {F} F  /  {C} C")
    print(f"Humidity = {H}%")
    time.sleep(1)
