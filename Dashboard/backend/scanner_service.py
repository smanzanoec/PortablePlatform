import logging
import os
from pathlib import Path
from typing import Optional

from sqlmodel import Session, select

from . import config
from .database import engine
from .models import Experiment, ExperimentFile, Recipe, SuppressedRecipe

logger = logging.getLogger(__name__)

SENSOR_SUFFIXES = {
    "_bme.csv": "sensor_bme",
    "_chiller.csv": "sensor_chiller",
    "_conductivitysensor.csv": "sensor_conductivity",
    "_thermocouple.csv": "sensor_thermocouple",
}


def add_file_if_not_exists(session: Session, exp_id: int, file_type: str, file_path: str) -> bool:
    existing = session.exec(
        select(ExperimentFile).where(
            ExperimentFile.experiment_id == exp_id, ExperimentFile.file_path == file_path
        )
    ).first()
    if existing:
        return False
    session.add(ExperimentFile(experiment_id=exp_id, file_type=file_type, file_path=file_path))
    return True


def attach_log_files(session: Session, exp_id: int, log_files_dir: Path) -> int:
    """Record every file under ``log_files_dir`` against the experiment."""
    added = 0
    if not log_files_dir.is_dir():
        return 0
    for root, _dirs, files in os.walk(log_files_dir):
        for fn in files:
            if fn.startswith("._"):
                continue
            if add_file_if_not_exists(session, exp_id, "log", os.path.join(root, fn)):
                added += 1
    return added


def find_primary_log(log_files_dir: Path, name: str) -> Optional[str]:
    """Prefer <name>_step_durations.tsv, else any <name>*.tsv."""
    if not log_files_dir.is_dir():
        return None
    step_path = log_files_dir / f"{name}_step_durations.tsv"
    if step_path.exists():
        return str(step_path)
    for root, _dirs, files in os.walk(log_files_dir):
        for fn in files:
            if fn.endswith(".tsv") and fn.startswith(name):
                return os.path.join(root, fn)
    return None


def scan_history() -> None:
    if config.SCAN_DIR is None:
        logger.info("BBOT_DATA_DIR not set; skipping experiment history scan")
        return
    logger.info("Scanning for past experiments in %s", config.SCAN_DIR)
    with Session(engine) as session:
        for root, dirs, _files in os.walk(config.SCAN_DIR):
            if "logs" in dirs:
                process_log_dir(session, os.path.join(root, "logs"), root)
        session.commit()


def process_log_dir(session: Session, log_dir: str, project_path: str) -> None:
    log_files_dir = os.path.join(log_dir, "log_files")
    log_sensors_dir = os.path.join(log_dir, "log_sensors")
    if not os.path.exists(log_files_dir):
        return

    for r, _d, f in os.walk(log_files_dir):
        for file in f:
            if file.startswith("._") or not file.endswith("_step_durations.tsv"):
                continue
            full_path = os.path.join(r, file)
            experiment_name = file.replace("_step_durations.tsv", "")

            start_time = 0.0
            try:
                with open(full_path, "r") as f_obj:
                    parts = f_obj.readline().split("\t")
                    if len(parts) > 1 and parts[0] == "start":
                        start_time = float(parts[1])
            except (OSError, ValueError) as e:
                logger.warning("Error parsing start time for %s: %s", file, e)

            # Identify a scanned run by its log file, not its name: names repeat.
            experiment = session.exec(select(Experiment).where(Experiment.log_path == full_path)).first()
            if not experiment:
                experiment = Experiment(
                    name=experiment_name,
                    start_time=start_time,
                    project_path=project_path,
                    status="Completed",
                    log_path=full_path,
                )
                logger.info("Found experiment: %s", experiment_name)
            else:
                experiment.start_time = start_time
                experiment.project_path = project_path
            session.add(experiment)
            session.commit()
            session.refresh(experiment)

            add_file_if_not_exists(session, experiment.id, "log", full_path)
            find_sensor_files(session, experiment.id, experiment_name, log_sensors_dir)
            session.commit()


def find_sensor_files(session: Session, exp_id: int, experiment_name: str, log_sensors_dir: str) -> None:
    if not os.path.exists(log_sensors_dir):
        return
    for r, _d, f in os.walk(log_sensors_dir):
        for file in f:
            if file.startswith("._") or not file.endswith(".csv"):
                continue
            # "Name_" prefix, so Exp1 does not pick up Exp10's files.
            if not file.startswith(experiment_name + "_"):
                continue
            file_type = next((t for suffix, t in SENSOR_SUFFIXES.items() if suffix in file), "sensor_unknown")
            add_file_if_not_exists(session, exp_id, file_type, os.path.join(r, file))


def scan_recipes() -> None:
    scan_paths = [p for p in (config.SCAN_DIR, config.GENERATED_DIR) if p is not None and p.is_dir()]
    logger.info("Scanning for recipes (XDL/JSON) in %s", [str(p) for p in scan_paths])

    with Session(engine) as session:
        suppressed = {
            (s.directory, s.xdl_file, s.json_file) for s in session.exec(select(SuppressedRecipe)).all()
        }
        existing = {(r.directory, r.xdl_file, r.json_file) for r in session.exec(select(Recipe)).all()}

        for scan_path in scan_paths:
            for root, _dirs, files in os.walk(scan_path):
                # Don't offer the snapshot copies inside run bundles as recipes.
                if "Runs" in Path(root).relative_to(scan_path).parts:
                    continue
                file_set = {f for f in files if not f.startswith("._")}
                for xdl in sorted(f for f in file_set if f.endswith(".xdl")):
                    basename = os.path.splitext(xdl)[0]
                    matching_json = f"{basename}.json"
                    if matching_json not in file_set:
                        continue
                    key = (root, xdl, matching_json)
                    if key in suppressed or key in existing:
                        continue
                    session.add(Recipe(directory=root, xdl_file=xdl, json_file=matching_json, name=basename))
                    existing.add(key)
                    logger.info("Added new recipe: %s in %s", basename, root)

        # Drop recipes whose files no longer exist.
        for recipe in session.exec(select(Recipe)).all():
            if not (
                os.path.exists(os.path.join(recipe.directory, recipe.xdl_file))
                and os.path.exists(os.path.join(recipe.directory, recipe.json_file))
            ):
                logger.info("Removing recipe with missing files: %s in %s", recipe.name, recipe.directory)
                session.delete(recipe)
        session.commit()
