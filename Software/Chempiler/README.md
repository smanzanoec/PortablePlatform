# Chempiler

Chempiler is the base layer for operating the Chemputer and BaristaBot platforms. It maps a platform graph onto device drivers and provides the controller that XDL uses to execute steps.

## Authors

- Graham Keenan - Graham.Keenan@glasgow.ac.uk
- Sebastian Steiner - s.steiner.1@research.gla.ac.uk
- Hessam Mehr - hessam.mehr@glasgow.ac.uk
- Matthew Craven - matthew.craven@glasgow.ac.uk
- J. Sebastián Manzano - sebastian.manzano@glasgow.ac.uk

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- networkx, numpy, pyserial, and OpenCV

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
from chempiler import Chempiler
import ChemputerAPI
import SerialLabware

c = Chempiler(
    experiment_code="my-experiment",
    graph_file="my-graph.json",
    output_dir="experiments/my-experiment",
    simulation=True,
    device_modules=[ChemputerAPI, SerialLabware],
)
```

`graph_file` is the JSON graph of pumps, valves, vessels, and sensors. `device_modules` lists the packages that provide those device classes. BaristaBot runs pass both `ChemputerAPI` and `SerialLabware`. Set `simulation=True` to run without hardware.

XDL uses this controller after a procedure is prepared:

```python
from xdl import XDL
from baristabotxdl import BaristabotPlatform

xdl = XDL(xdl="nardil.xdl", platform=BaristabotPlatform)
xdl.prepare_for_execution(graph_file="nardil.json", testing=True)
xdl.execute(c)
```

## Tests

```bash
../../.venv/bin/python -m pytest tests -rf
```

The tests also need `ChemputerAPI` and `SerialLabware`.

## License

AGPL-3.0. See `LICENSE.txt`.
