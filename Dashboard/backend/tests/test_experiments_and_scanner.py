import os
import shutil

from sqlmodel import Session, select

from backend.database import engine
from backend.models import Experiment, ExperimentFile, Recipe
from backend.scanner_service import scan_history, scan_recipes


def _make_scanned_project(root, exp_names):
    """<root>/logs/log_files/<name>_step_durations.tsv plus a recipe and sensors."""
    log_files = root / "logs" / "log_files"
    sensors = root / "logs" / "log_sensors"
    log_files.mkdir(parents=True)
    sensors.mkdir(parents=True)
    for name in exp_names:
        (log_files / f"{name}_step_durations.tsv").write_text("start\t1700000000\n")
        (sensors / f"{name}_bme.csv").write_text("t,p\n1,2\n")
    (root / "recipe.xdl").write_text("<Synthesis/>")
    (root / "recipe.json").write_text("{}")


def test_deleting_scanned_experiment_keeps_project_folder(client, data_dir):
    project = data_dir / "projA"
    _make_scanned_project(project, ["Exp1", "Exp10"])
    scan_history()

    with Session(engine) as s:
        exp1 = s.exec(select(Experiment).where(Experiment.name == "Exp1")).one()
        assert exp1.project_path == str(project)
        exp1_id = exp1.id

    r = client.delete(f"/experiments/{exp1_id}")
    assert r.status_code == 200

    # Only Exp1's own files are gone; recipes and Exp10 survive.
    assert project.is_dir()
    assert (project / "recipe.xdl").exists()
    assert not (project / "logs/log_files/Exp1_step_durations.tsv").exists()
    assert not (project / "logs/log_sensors/Exp1_bme.csv").exists()
    assert (project / "logs/log_files/Exp10_step_durations.tsv").exists()
    assert (project / "logs/log_sensors/Exp10_bme.csv").exists()
    shutil.rmtree(project)


def test_deleting_dashboard_run_removes_its_bundle(client, data_dir):
    bundle = data_dir / "projB" / "Runs" / "2026-01-01_00-00-00_X"
    bundle.mkdir(parents=True)
    (bundle / "recipe.xdl").write_text("x")
    with Session(engine) as s:
        exp = Experiment(name="X", start_time=0, project_path=str(bundle), status="Completed", log_path="")
        s.add(exp)
        s.commit()
        exp_id = exp.id
    assert client.delete(f"/experiments/{exp_id}").status_code == 200
    assert not bundle.exists()
    assert (data_dir / "projB").exists()
    shutil.rmtree(data_dir / "projB")


def test_same_experiment_name_in_two_projects_gives_two_records(data_dir):
    _make_scanned_project(data_dir / "p1", ["Same"])
    _make_scanned_project(data_dir / "p2", ["Same"])
    scan_history()
    scan_history()  # re-scanning must not duplicate
    with Session(engine) as s:
        rows = s.exec(select(Experiment).where(Experiment.name == "Same")).all()
        assert len(rows) == 2
        files = s.exec(select(ExperimentFile)).all()
        assert len(files) == 4  # tsv + csv for each
    shutil.rmtree(data_dir / "p1")
    shutil.rmtree(data_dir / "p2")


def test_scan_recipes_adds_and_removes_stale(data_dir):
    d = data_dir / "recipes"
    d.mkdir()
    (d / "r.xdl").write_text("<Synthesis/>")
    (d / "r.json").write_text("{}")
    scan_recipes()
    scan_recipes()
    with Session(engine) as s:
        assert len(s.exec(select(Recipe)).all()) == 1

    os.remove(d / "r.xdl")
    scan_recipes()
    with Session(engine) as s:
        assert s.exec(select(Recipe)).all() == []
    shutil.rmtree(d)


def test_recipe_unique_index_exists():
    with engine.connect() as conn:
        names = {row[1]: row[2] for row in conn.exec_driver_sql("PRAGMA index_list('recipe')").fetchall()}
        exp_idx = {row[1]: row[2] for row in conn.exec_driver_sql("PRAGMA index_list('experiment')").fetchall()}
    assert names.get("uq_recipe_files") == 1
    assert exp_idx.get("ix_experiment_name") == 0
