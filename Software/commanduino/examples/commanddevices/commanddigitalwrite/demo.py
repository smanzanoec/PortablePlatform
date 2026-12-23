import logging
import time

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)


cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commanddigitalwrite/demo.json"
)


for _i in range(10):
    cmdMng.D1.high()
    time.sleep(1)
    cmdMng.D1.low()
    time.sleep(1)
