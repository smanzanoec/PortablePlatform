import logging
import shutil
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..database import get_session
from ..models import Experiment, ExperimentFile
from ..paths import is_allowed, resolve_allowed
from ..runner_service import runner_service
from ..scanner_service import attach_log_files

logger = logging.getLogger(__name__)
router = APIRouter(tags=["experiments"])


def _is_run_bundle(path: Path) -> bool:
    """Folders created by the runner for a single run: .../Runs/<timestamp>_<name>."""
    return path.parent.name == "Runs"


@router.get("/experiments", response_model=List[Experiment])
def get_experiments(session: Session = Depends(get_session)):
    return session.exec(select(Experiment).order_by(Experiment.start_time.desc())).all()


@router.get("/experiments/{experiment_id}", response_model=Experiment)
def get_experiment(experiment_id: int, session: Session = Depends(get_session)):
    experiment = session.get(Experiment, experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment


@router.get("/experiments/{experiment_id}/files", response_model=List[ExperimentFile])
def get_experiment_files(experiment_id: int, session: Session = Depends(get_session)):
    return session.exec(select(ExperimentFile).where(ExperimentFile.experiment_id == experiment_id)).all()


@router.post("/experiments/{experiment_id}/rescan")
def rescan_experiment_files(experiment_id: int, session: Session = Depends(get_session)):
    exp = session.get(Experiment, experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    base = resolve_allowed(exp.project_path)
    if not base.is_dir():
        raise HTTPException(status_code=400, detail="Invalid project_path")
    added = attach_log_files(session, experiment_id, base / "log_files")
    session.commit()
    return {"added": added}


@router.delete("/experiments/{experiment_id}")
def delete_experiment(experiment_id: int, session: Session = Depends(get_session)):
    exp = session.get(Experiment, experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if exp.status == "Running" and runner_service.current_experiment_id == experiment_id:
        raise HTTPException(status_code=409, detail="Stop the experiment before deleting it")

    files = session.exec(select(ExperimentFile).where(ExperimentFile.experiment_id == experiment_id)).all()
    removed: List[str] = []

    project = Path(exp.project_path) if exp.project_path else None
    if project is not None and _is_run_bundle(project) and is_allowed(str(project)):
        # A dashboard run owns its whole bundle folder.
        bundle = resolve_allowed(str(project), must_exist=False)
        if bundle.is_dir():
            try:
                shutil.rmtree(bundle)
            except OSError as e:
                raise HTTPException(status_code=500, detail=f"Failed to remove run folder: {e}")
            removed.append(str(bundle))
    else:
        # A scanned experiment shares its project folder with recipes and other
        # experiments: delete only the files recorded for this experiment.
        for f in files:
            if not is_allowed(f.file_path):
                continue
            path = resolve_allowed(f.file_path, must_exist=False)
            if path.is_file():
                try:
                    path.unlink()
                    removed.append(str(path))
                except OSError as e:
                    logger.warning("Could not delete %s: %s", path, e)

    for f in files:
        session.delete(f)
    session.delete(exp)
    session.commit()
    return {"deleted": True, "removed": removed}
