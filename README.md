# PortablePlatform

Software used to run the portable platform (BaristaBot) using reactionware cartridges for the multi-step synthesis of organic molecules, oligopeptides and oligonucleotides.

This software accompanies the publication [An autonomous portable platform for universal chemical synthesis](https://www.nature.com/articles/s41557-022-01016-w) in Nature Chemistry.

This `main` branch vendors the current platform libraries, wheels, and the BaristaBot dashboard. The 2022 publication snapshot, with the paper recipes and original code, is on the `paper` branch.

![TOC](https://user-images.githubusercontent.com/66082892/167713065-17d0f00e-be48-4c45-879f-a1e9b85270f5.png)

## Authors

* J. Sebastián Manzano
* Wenduan Hou
* Sergey S. Zalesskiy
* Przemyslaw Frei
* Hsin Wang
* Philip J. Kitson
* Leroy Cronin

## Requirements

* Python 3.12
* [uv](https://docs.astral.sh/uv/)
* Node.js 20+ and npm

## Install

```bash
./install.sh
```

The installer creates `.venv` with Python 3.12, installs the wheels in `Software/wheels`, installs the dashboard backend, installs the profile-analysis packages (`matplotlib`, `seaborn`, `openpyxl`), and runs `npm install` in `Dashboard/`.

The platform wheels are installed with these pins:

* `numpy<2`
* `pymodbus>=2.5.3,<3`
* `python-engineio>=3.13,<4`
* `setuptools<81`

If `Dashboard/.env` is missing, the installer writes it with `BBOT_DATA_DIR`, `BBOT_PYTHON`, `BBOT_GENERATED_DIR`, and `BBOT_XDL_OUTPUT_DIR`.

## Run the dashboard

```bash
./start_dashboard.sh
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The API listens on `127.0.0.1:8000`. The dashboard reads recipes from `Experiments/` by default. A recipe is listed when a folder contains a matching `.xdl` and `.json` pair.

The API has no authentication and can drive lab hardware. It listens on localhost only.

## Layout

* `Dashboard/`: BaristaBot control interface
* `Experiments/`: recipe folder scanned by the dashboard. This branch ships with no recipes.
* `Software/`: vendored platform packages and wheels
* `Firmware/`: Sensorhub firmware
* `install.sh`: creates the virtualenv and installs Python and Node dependencies
* `start_dashboard.sh`: starts the dashboard backend and frontend

## Code

The following packages are vendored under `Software/` and installed from `Software/wheels/`:

| Package | Source | Wheel |
|---|---|---|
| XDL | `Software/xdl` | `xdl-1.6.0` |
| BaristabotXDL | `Software/baristabotxdl` | `baristabotxdl-0.1.1` |
| Chempiler | `Software/Chempiler` | `chempiler-2.1.0` |
| ChemputerAPI | `Software/chemputerapi` | `chemputerapi-2.1.0` |
| SerialLabware | `Software/SerialLabware` | `seriallabware-2.0b2` |
| ccad | `Software/ccad` | `ccad-2.0` |
| Commanduino | `Software/commanduino` | `commanduino-0.1.0` |
| CommanduinoLabware | `Software/commanduinolabware` | `commanduinolabware-0.1.0` |
| AnalyticalLabware | `Software/analyticallabware` | `analyticallabware-2.2.1` |

Each package uses `pyproject.toml` and is built with `uv`. To rebuild a wheel from the vendored source:

```bash
cd Software/xdl
uv build --out-dir ../wheels
```

## Experiment files

This branch does not include synthesis recipes. The dashboard scans `Experiments/` and lists a recipe when a folder contains a matching `.xdl` and `.json` file.

The paper recipes and the original 2022 code are on the `paper` branch.

## Firmware

Firmware used for the Sensorhub can be found [here](Firmware/sensorhub_firmware-v2/).

## Profile analysis

Pressure profile analysis for the synthesis of Nardil can be found [here](Software/profile_analysis/).

The analysis is based on calculating the Wasserstein Distance between new runs and a standardized profile pressure (average of three successful synthesis). The obtained metric can be used to determine if the reaction was successful, and to validate and assess failed experimental steps.

After `./install.sh`, run the analysis from that folder:

```bash
cd Software/profile_analysis
../../.venv/bin/python test.py
```

`test.py` uses standards `SMZ2-059-nardil`, `SMZ2-061-nardil`, and `SMZ2-065-nardil` and writes `Standard.xlsx`.

![Figure-5](https://user-images.githubusercontent.com/66082892/167724818-b84f7e00-fc0a-4898-ba24-ddecd3b0b39c.png)

## License

This repository is licensed under AGPL-3.0. See `LICENSE`.
