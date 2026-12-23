import logging
import time

from commanduino import CommandManager

logging.basicConfig(level=logging.INFO)


cmdMng = CommandManager.from_configfile(
    "./examples/commanddevices/commandanalogwrite/demo.json"
)


for _i in range(10):
    cmdMng.A1.set_pwm_value(255)
    time.sleep(1)
    cmdMng.A1.set_pwm_value(0)
    time.sleep(1)
    cmdMng.A1.set_pwm_value(50)
    time.sleep(1)
    cmdMng.A1.set_pwm_value(0)
    time.sleep(1)
