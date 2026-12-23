# SerialLabware

SerialLabware is a Python library for controlling common chemical laboratory hardware from automation scripts. This PortablePlatform copy is version `2.0beta2`.

The library grew out of the SerialLabware work by Sebastian Steiner and Stefan Glatzel in the Cronin Group, and later PyLabware. The current package exports the device classes used by the BaristaBot graphs, including `PolarBearPlus`, `C3000SyringePump`, and `RCTDigitalHotplate`.

## Authors

- Sergey Zalesskiy - s.zalesskiy@gmail.com
- J. Sebastián Manzano - sebastian.manzano@glasgow.ac.uk

## Features

- A consistent command set for each device type.
- Serial, TCP/UDP, and HTTP transports.
- Simulation mode for testing without hardware.
- Device drivers for Buchi, Heidolph, Huber, IDEX, IKA, JULABO, Polar Bear, Tricontinent, and Vacuubrand equipment.

## Requirements

- Python 3.9 or newer. PortablePlatform uses Python 3.12.
- [uv](https://docs.astral.sh/uv/)
- pyserial, pymodbus 2.x, requests, PyYAML, numpy, and pydantic

`pymodbus` 3 is incompatible with this package.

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
from SerialLabware import PolarBearPlus, C3000SyringePump, RCTDigitalHotplate

chiller = PolarBearPlus(
    device_name="chiller",
    connection_mode="modbustcp",
    address="192.168.1.10",
    port=502,
)
pump = C3000SyringePump(
    device_name="pump",
    connection_mode="tcpip",
    address="192.168.1.11",
    port=5000,
    switch_address="1",
)
hotplate = RCTDigitalHotplate(
    device_name="hotplate",
    connection_mode="serial",
    address=None,
    port="/dev/ttyUSB0",
)
```

`PolarBearPlus` uses Modbus TCP. `C3000SyringePump` needs the pump `switch_address`. Chempiler loads these classes from the graph when `SerialLabware` is passed in `device_modules`. The dashboard operations page controls `PolarBearPlus` and `C3000SyringePump` directly.

## Examples

Example scripts and notebooks live in `SerialLabware/examples/`.

## License

AGPL-3.0. See `LICENSE`.
