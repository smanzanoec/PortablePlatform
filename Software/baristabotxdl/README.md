# BaristabotXDL

Bindings that map XDL procedures onto the BaristaBot portable platform. The package provides `BaristabotPlatform`, the BaristaBot step library, graph generation for reactionware cartridges, and the executor used by the dashboard runner.

## Requirements

* Python 3.12
* [uv](https://docs.astral.sh/uv/)
* The other PortablePlatform packages: `xdl`, `chempiler`, `ChemputerAPI`, `SerialLabware`, `commanduinolabware`, `ccad`, and `AnalyticalLabware`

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

`pyproject.toml` resolves the sibling packages from the other folders under `Software/`.

## Usage

```python
from xdl import XDL
from baristabotxdl import BaristabotPlatform

xdl = XDL(xdl="nardil.xdl", platform=BaristabotPlatform)
xdl.prepare_for_execution(graph_file="nardil.json", testing=True)
```

The dashboard runner loads the same platform through `Dashboard/universal_runner.py`.

## License

AGPL-3.0. See `LICENSE`.
