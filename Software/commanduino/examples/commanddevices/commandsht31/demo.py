import logging
import time

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)

cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commandsht31/demo.json"
)

for _i in range(10):
    C = cmdMng.sht31.get_celsius()
    H = cmdMng.sht31.get_humidity()
    print("###")
    print(f"Temperature = {C} C")
    print(f"Humidity = {H}%")
    time.sleep(1)
