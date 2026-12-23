import time

import pytest
from sqlmodel import Session, select

from backend import config
from backend.database import engine
from backend.models import Experiment
from backend.runner_service import runner_service


@pytest.fixture
def recipe(data_dir):
    d = data_dir / "runrecipe"
    d.mkdir(exist_ok=True)
    (d / "r.xdl").write_text("<Synthesis/>")
    (d / "r.json").write_text('{"nodes": [{"connection_mode": "simulated"}]}')
    return d


@pytest.fixture
def fake_runner(tmp_path, monkeypatch):
    """Replace universal_runner.py with a script whose behaviour we control."""

    def install(body: str):
        script = tmp_path / "runner.py"
        script.write_text("import sys, time\n" + body)
        monkeypatch.setattr(config, "RUNNER_SCRIPT", script)

    return install


def _wait_until_idle(timeout=15):
    deadline = time.time() + timeout
    while runner_service.is_running and time.time() < deadline:
        time.sleep(0.05)
    assert not runner_service.is_running


def _run(client, recipe, name="Exp"):
    r = client.post(
        "/run",
        json={"xdl_path": str(recipe / "r.xdl"), "json_path": str(recipe / "r.json"), "experiment_name": name},
    )
    assert r.status_code == 200, r.text
    return r.json()["experiment_id"]


def _status(exp_id):
    with Session(engine) as s:
        return s.get(Experiment, exp_id).status


def test_successful_run_is_completed(client, recipe, fake_runner):
    fake_runner("print('hello'); sys.exit(0)")
    exp_id = _run(client, recipe)
    _wait_until_idle()
    assert _status(exp_id) == "Completed"
    assert "hello" in "".join(runner_service.logs.read_from(0)[0])


def test_crashing_run_is_failed(client, recipe, fake_runner):
    fake_runner("raise SystemExit(3)")
    exp_id = _run(client, recipe)
    _wait_until_idle()
    assert _status(exp_id) == "Failed"


def test_stopped_run_is_stopped(client, recipe, fake_runner):
    fake_runner("print('started', flush=True); time.sleep(60)")
    exp_id = _run(client, recipe)
    time.sleep(0.5)
    assert client.post("/stop").json()["status"] == "stopping"
    _wait_until_idle()
    assert _status(exp_id) == "Stopped"


def test_rerunning_same_name_keeps_both_runs(client, recipe, fake_runner):
    fake_runner("sys.exit(0)")
    first = _run(client, recipe, "Repeat")
    _wait_until_idle()
    time.sleep(1.1)  # bundle folders are timestamped to the second
    second = _run(client, recipe, "Repeat")
    _wait_until_idle()
    assert first != second
    with Session(engine) as s:
        rows = s.exec(select(Experiment).where(Experiment.name == "Repeat_simulation")).all()
        assert len(rows) == 2
        assert rows[0].project_path != rows[1].project_path


def test_run_rejects_paths_outside_data(client, outside_dir):
    (outside_dir / "x.xdl").write_text("")
    (outside_dir / "x.json").write_text("{}")
    r = client.post(
        "/run",
        json={
            "xdl_path": str(outside_dir / "x.xdl"),
            "json_path": str(outside_dir / "x.json"),
            "experiment_name": "n",
        },
    )
    assert r.status_code == 403


def test_prompt_without_newline_is_streamed(client, recipe, fake_runner):
    fake_runner("sys.stdout.write('Continue? '); sys.stdout.flush(); line = sys.stdin.readline(); print('got', line.strip())")
    _run(client, recipe)
    deadline = time.time() + 5
    while "Continue?" not in "".join(runner_service.logs.read_from(0)[0]) and time.time() < deadline:
        time.sleep(0.05)
    assert "Continue?" in "".join(runner_service.logs.read_from(0)[0])
    assert client.post("/input", params={"text": "yes"}).json()["status"] == "sent"
    _wait_until_idle()
    assert "got yes" in "".join(runner_service.logs.read_from(0)[0])
