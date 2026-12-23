"""
Custom package for managing different Arduino devices to be used in the Commanduino Library.

.. moduleauthor:: Jonathan Grizou <Jonathan.Grizou@gla.ac.uk>

"""

from .commandaccelstepper import CommandAccelStepper
from .commandanalogread import CommandAnalogRead
from .commandanalogwrite import CommandAnalogWrite
from .commandbme280 import CommandBME280
from .commanddallas import CommandDallas
from .commanddevice import CommandDevice
from .commanddigitalread import CommandDigitalRead
from .commanddigitalwrite import CommandDigitalWrite
from .commandlinearaccelstepper import CommandLinearAccelStepper
from .commandmax31865 import CommandMAX31865
from .commandmcp9600 import CommandMCP9600 
from .commandpca9548a import CommandPCA9548A
from .commandservo import CommandServo
from .commandsht1x import CommandSHT1X
from .commandsht31 import CommandSHT31
from .commandtcs34725 import CommandTCS34725
from .commandsa89bsd import CommandSA89BSD
from .commandmpm281pt import CommandMPM281PT
from .register import add_to_bonjour_register

# default
add_to_bonjour_register("TEMPLATE", CommandDevice)

# digital
add_to_bonjour_register("DIGITALREAD", CommandDigitalRead)
add_to_bonjour_register("DIGITALWRITE", CommandDigitalWrite)

# analog
add_to_bonjour_register("ANALOGREAD", CommandAnalogRead)
add_to_bonjour_register("ANALOGWRITE", CommandAnalogWrite)

# servo
add_to_bonjour_register("SERVO", CommandServo)

# commandlinearaccelstepper
add_to_bonjour_register("LINEARACCELSTEPPER", CommandLinearAccelStepper)

# commandaccelstepper
add_to_bonjour_register("ACCELSTEPPER", CommandAccelStepper)

# Temperature sensors SHT1X
add_to_bonjour_register("SHT1X", CommandSHT1X)

# Temperature sensors SHT31
add_to_bonjour_register("SHT31", CommandSHT31)

# Dallas temperature sensors
add_to_bonjour_register("DALLAS", CommandDallas)

# PCA9548A I2C multiplexer
add_to_bonjour_register("PCA9548A", CommandPCA9548A)

# RTD amplifier board MAX31685
add_to_bonjour_register("MAX31865", CommandMAX31865)

# RGB sensor TCS34725
add_to_bonjour_register("TCS34725", CommandTCS34725)

# Pressure sensors BME280
add_to_bonjour_register("BME280", CommandBME280)

# Thermocouple MCP9600
add_to_bonjour_register("MCP9600", CommandMCP9600)

# Pressure sensors SA89BSD
add_to_bonjour_register("SA89BSD", CommandSA89BSD)

# Pressure sensors MPM281PT
add_to_bonjour_register("MPM281PT", CommandMPM281PT)