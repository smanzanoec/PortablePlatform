# ChemputerAPI

ChemputerAPI controls Chemputer pumps, valves, pneumatic hardware, and BaristaBot sensors. It exports `ChemputerPump`, `ChemputerValve`, `PneumaticController`, `BaristaBotPneumaticController`, `BME280Sensor`, `SA89BSDSensor`, and `MCP9600Thermocouple`.

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- `commanduinolabware`
- `SerialLabware`

The default network configuration uses `192.168.1.255`.

## Install

PortablePlatform installs this package from `Software/wheels`:

```bash
./install.sh
```

To rebuild the wheel from this folder:

```bash
uv build --out-dir ../wheels
```

To install this source tree into the PortablePlatform virtualenv:

```bash
uv pip install --python ../../.venv/bin/python -e .
```

## Usage

```python
from ChemputerAPI import (
    BaristaBotPneumaticController,
    BME280Sensor,
    ChemputerPump,
    ChemputerValve,
)

pump = ChemputerPump("192.168.1.10", name="pump")
valve = ChemputerValve("192.168.1.11", name="valve")
pneumatics = BaristaBotPneumaticController(
    device_name="pneumatics",
    connection_mode="serial",
    address=None,
    port="/dev/ttyACM0",
    simulation=True,
)
sensor = BME280Sensor(
    device_name="bme280",
    connection_mode="serial",
    address=None,
    port="/dev/ttyACM0",
    simulation=True,
)
print(sensor.get_pressure(), sensor.get_temperature(), sensor.get_humidity())
```

Each pump and valve starts a UDP keepalive when it is created. The devices reset themselves if that keepalive stops. Only one keepalive should run for a given device at a time.

Chempiler loads these classes from the graph when `ChemputerAPI` is passed in `device_modules`. The dashboard operations page controls `BaristaBotPneumaticController`, `BME280Sensor`, `MCP9600Thermocouple`, and `SA89BSDSensor`.

## Project structure

```
.
├── ChemputerAPI            # API, device classes, sensors, and examples
│   └── examples            # Device configuration and usage examples
├── docs                    # Documentation files
├── tests                   # Device tests
├── LICENSE.txt
└── README.md
```

## Authors

- Graham Keenan
- Sebastian Steiner
- Hessam Mehr
- Matthew Craven
- Alex Hammer
- J. Sebastián Manzano

## Acknowledgments

- Stefan Glatzel
- Trevor Hinkley
- Sergey Zalesskiy

## License

AGPL-3.0. See `LICENSE.txt`.
