# BaristaBot Dashboard

A comprehensive control interface for the **BaristaBot** and **Chemputer** automation platforms. This dashboard enables real-time hardware control, protocol execution (XDL), and experiment monitoring through a modern, responsive web interface.

## Architecture

*   **Frontend**: React, TypeScript, Vite, Mantine UI.
*   **Backend**: Python, FastAPI, SQLModel (SQLite).
*   **Communication**: REST API + WebSockets (for live logs).

## Features

### 1. Operations Control
Direct hardware control with a unified **"Large Inline Cards"** interface, allowing for persistent parameter entry and immediate execution.

*   **[SerialLabware](src/pages/operations/SerialLabware.tsx)**: 
    *   Manage `PolarBearPlus` (Temperature control) and `C3000SyringePump` (Fluid handling).
    *   Supports connection/disconnection and direct command execution (e.g., `withdraw`, `set_temperature`).
*   **[Chemputer API](src/pages/operations/ChemputerAPI.tsx)**: 
    *   Control `PneumaticController` (Vacuum/Nitrogen switching).
    *   Monitor sensors (`BME280` Pressure/Humidity, `MCP9600` Thermocouple) with live polling.
*   **[XDL Controller](src/pages/operations/XDLController.tsx)**: 
    *   Load graph/JSON configurations.
    *   Initialize the platform and execute chemical protocols (e.g., `add`, `transfer`, `separate`).

### 2. Experiment Management
*   **Run Experiment**: Configure and launch new automation runs based on XDL recipes. Each run gets its own
    folder, `<recipe folder>/Runs/<timestamp>_<name>/`, holding a snapshot of the recipe and its logs, and its
    own history entry (re-using a name never overwrites an earlier run). A run ends as *Completed*, *Failed*
    (non-zero exit), *Stopped* (by the user) or *Interrupted* (the backend restarted mid-run).
*   **Dashboard/History**: View past experiments, status, and full execution logs. Deleting a dashboard run
    removes its run folder; deleting an experiment found by scanning removes only that experiment's log and
    sensor files, never the surrounding project folder.
*   **Visualizer**: Real-time charts for visualizing sensor data streams.

### 3. Device Management
*   **Graph Import**: Seamlessly import device configurations directly from Graph JSON files.
*   **Manual Control**: Add devices manually or import them in batch.
*   **State Tracking**: Real-time connection status (Connected/Disconnected) and parameter persistence.

## Getting Started

This copy of the dashboard is part of PortablePlatform. Install and start it from the repository root:

```bash
./install.sh
./start_dashboard.sh
```

`install.sh` creates the Python 3.12 virtualenv, installs the platform wheels, installs the backend requirements, and runs `npm install` in this folder. It also writes `.env` if that file is missing.

### Prerequisites
*   Node.js 20+ and npm
*   Python 3.12
*   [uv](https://docs.astral.sh/uv/)
*   The Chemputer packages (`ChemputerAPI`, `SerialLabware`, `chempiler`, `xdl`, `baristabotxdl`), installed from `Software/wheels` by `install.sh`. They are not on PyPI.
    The dashboard starts without them; hardware and run endpoints then report what is missing.

### Configuration

PortablePlatform writes `.env` during install. To configure the dashboard by hand, copy `.env.example` to `.env` and set at least `BBOT_DATA_DIR`. `start_app.sh` loads `.env` automatically;
if you start the backend yourself, export the variables first.

| Variable | Default | Purpose |
|---|---|---|
| `BBOT_DATA_DIR` | *(none)* | Folder scanned for recipes and past experiment logs |
| `BBOT_PYTHON` | backend's interpreter | Python used to run experiments (needs the Chemputer packages) |
| `BBOT_GENERATED_DIR` | `./generated_recipes` | Where recipes created in the dashboard are saved |
| `BBOT_DB_PATH` | `backend/experiments.db` | SQLite database |
| `BBOT_XDL_OUTPUT_DIR` | `./logs` | Output of interactive XDL controller sessions |
| `BBOT_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Origins allowed to call the API directly |

The API only reads and writes files inside `BBOT_DATA_DIR` and `BBOT_GENERATED_DIR`, and only
`.xdl`/`.json` recipe files can be edited through it.

### Run everything

From the PortablePlatform root:

```bash
./start_dashboard.sh
```

To start this folder directly after `./install.sh`:

```bash
./start_app.sh
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The frontend calls the API at `/api`, which the
Vite dev server forwards to the backend on port 8000.

> **Security:** the API has no authentication and can drive lab hardware. It listens on localhost only;
> set `BBOT_FRONTEND_HOST=0.0.0.0` to open the dashboard to other machines, and only do so on a trusted network.

### Running the parts separately

```bash
../.venv/bin/python -m uvicorn backend.main:app --reload --port 8000   # backend
npm run dev                                                              # frontend
```

### Docker (frontend)

The `Dockerfile` builds the frontend and serves it with nginx on port 8080. nginx forwards `/api`
to `BBOT_API_UPSTREAM` (default `http://host.docker.internal:8000`, i.e. a backend on the host):

```bash
docker build -t bbot-dashboard .
docker run -p 8080:8080 --add-host=host.docker.internal:host-gateway bbot-dashboard
```

The backend is not containerised because it needs the private Chemputer packages and direct hardware access.

### Tests and checks

```bash
npm run check                                              # typecheck, lint, frontend tests
uv pip install --python ../.venv/bin/python -r requirements-dev.txt
../.venv/bin/python -m pytest                              # backend tests
```

The same checks run in GitLab CI (`.gitlab-ci.yml`).

## Usage Guide

### Importing Devices
1.  Navigate to **Operations** -> Select a controller (e.g., **Serial Labware**).
2.  Click **"Import from Graph"**.
3.  Select your system's `graph.json` file.
4.  Check the devices you wish to import and click **"Import Selected"**.
5.  Devices will appear in the left sidebar. Click a device to open its control panel.

### Running an XDL Protocol
1.  Navigate to **Operations** -> **XDL Controller**.
2.  Select the **Directory** and **Graph JSON** file.
3.  Enter a unique **Experiment Name**.
4.  Click **"Initialize Platform"**.
5.  Once active, use the command grid to execute individual XDL steps or monitor the automated run.

## Styling & Theme
The application uses a custom **Teal** color theme (Digital Chemistry branding) built on top of the [Mantine](https://mantine.dev/) component library.
*   **Primary Color**: `#0a283f` (Navy Blue / Teal variant)
*   **Font**: Manrope

## Project Structure
*   `src/pages/`: Frontend views (Home, Run, History, Operations, ...).
*   `src/components/`: Shared UI (graph editor, live sensor panel, log output).
*   `src/hooks/`: `useLogSocket` (reconnecting log WebSocket), `useSensorSeries` (live sensor parsing).
*   `src/api/client.ts`: API client and types.
*   `backend/main.py`: FastAPI app; endpoints live in `backend/routers/`.
*   `backend/config.py`: All settings (environment variables above).
*   `backend/paths.py`: The single check that a client-supplied path is inside the data folders.
*   `backend/device_commands.py`: Commands the API may call on each device type. Add new UI commands here too.
*   `backend/*_service.py`: Experiment runner, recipe/history scanner, recipe generator and hardware services.
*   `universal_runner.py`: Subprocess that executes one XDL run.
*   `generated_recipes/`: Recipes created in the dashboard.

## License

AGPL-3.0. See `LICENSE`.
