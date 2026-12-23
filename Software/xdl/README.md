# XDL

XDL is the chemical description language used to write platform-independent synthesis procedures. This package loads an XDL file into an `XDL` object, prepares that procedure for a hardware graph, and executes it on a platform controller.

More information: https://croningroup.gitlab.io/chemputer/xdl/

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)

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

The optional `chemputer` extra installs `SerialLabware`, `ChemputerAPI`, `chempiler`, `commanduinolabware`, and `AnalyticalLabware` from the sibling folders under `Software/`.

## Usage

```python
from xdl import XDL

xdl = XDL("procedure.xdl")
print(xdl.steps)
```

BaristaBot execution uses `BaristabotPlatform` from `baristabotxdl`:

```python
from xdl import XDL
from baristabotxdl import BaristabotPlatform

xdl = XDL(xdl="nardil.xdl", platform=BaristabotPlatform)
xdl.prepare_for_execution(graph_file="nardil.json", testing=True)
```

## XDLController

`XDLController` exposes each step in a platform library as a Python method. The dashboard uses it for interactive hardware control: after the platform is initialized, a command such as `add` or `transfer` runs that XDL step immediately.

```python
from chempiler import Chempiler
from xdl import XDLController
from baristabotxdl import BaristabotPlatform
import ChemputerAPI
import SerialLabware

platform_controller = Chempiler(
    experiment_code="interactive",
    graph_file="nardil.json",
    output_dir="logs",
    simulation=True,
    device_modules=[ChemputerAPI, SerialLabware],
)
controller = XDLController(BaristabotPlatform, platform_controller, "nardil.json")
controller.add(reagent="water", vessel="reactor", volume="10 mL")
```

`XDLController(platform, platform_controller, graph_file)` builds one method per step, using snake case names such as `add`, `transfer`, and `heat_chill_to_temp`. The dashboard XDL Controller page calls the same object through `Dashboard/backend/xdl_controller_service.py`.

## License

AGPL-3.0. See `LICENSE`.
