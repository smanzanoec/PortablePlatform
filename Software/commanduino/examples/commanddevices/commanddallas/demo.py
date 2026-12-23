#!/usr/bin/python

import logging

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)

cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commanddallas/demo.json"
)


for _i in range(10):
    C = cmdMng.D1.get_celsius()
    print(f"Temperature = {C}°C")


if __name__ == "__main__":
    pass
