import codecs
import logging
import os
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlmodel import Session

from . import config
from .database import engine
from .graph_utils import graph_uses_simulation
from .log_stream import LogStream
from .models import Experiment, ExperimentFile
from .scanner_service import attach_log_files, find_primary_log

logger = logging.getLogger(__name__)

STOP_GRACE_SECONDS = 10


def safe_experiment_name(name: str) -> str:
    cleaned = "".join(c for c in name if c.isalnum() or c in "-_").strip()
    return cleaned or "Experiment"


class RunnerService:
    """Runs one experiment at a time as a subprocess and streams its output."""

    def __init__(self):
        self.lock = threading.Lock()
        self.logs = LogStream(max_chunks=20000)
        self.process: Optional[subprocess.Popen] = None
        self.is_running = False
        self.current_experiment_name: Optional[str] = None
        self.current_experiment_id: Optional[int] = None
        self._stop_requested = False

    def start_experiment(
        self, xdl_path: Path, json_path: Path, experiment_name: str, simulation: Optional[bool] = None
    ) -> int:
        with self.lock:
            if self.is_running:
                raise RuntimeError("Experiment is already running.")

            xdl_path, json_path = Path(xdl_path), Path(json_path)
            if simulation is None:
                simulation = graph_uses_simulation(json_path)
            suffix = "_simulation" if simulation else ""
            name = f"{safe_experiment_name(experiment_name)}{suffix}"

            # Each run gets its own bundle: <recipe dir>/Runs/<timestamp>_<name>/
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            bundle_dir = xdl_path.parent / "Runs" / f"{timestamp}_{name}"
            try:
                bundle_dir.mkdir(parents=True, exist_ok=True)
                bundled_xdl = bundle_dir / f"recipe{suffix}.xdl"
                bundled_json = bundle_dir / f"graph{suffix}.json"
                shutil.copy2(xdl_path, bundled_xdl)
                shutil.copy2(json_path, bundled_json)
            except OSError as e:
                raise RuntimeError(f"Failed to prepare run folder {bundle_dir}: {e}") from e

            cmd = [
                config.RUNNER_PYTHON, "-u", str(config.RUNNER_SCRIPT),
                "--xdl", str(bundled_xdl),
                "--graph", str(bundled_json),
                "--name", name,
                "--output", str(bundle_dir),
            ]
            if simulation:
                cmd.append("--simulation")
            logger.info("Starting run: %s", " ".join(cmd))

            self.logs.clear()
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                cwd=config.PROJECT_ROOT,
            )

            # Always a new record: re-using a name must not overwrite an earlier run.
            with Session(engine) as session:
                exp = Experiment(
                    name=name,
                    start_time=datetime.now().timestamp(),
                    project_path=str(bundle_dir),
                    status="Running",
                    log_path="",
                )
                session.add(exp)
                session.commit()
                session.refresh(exp)
                for ftype, fpath in (("xdl", bundled_xdl), ("graph", bundled_json)):
                    session.add(ExperimentFile(experiment_id=exp.id, file_type=ftype, file_path=str(fpath)))
                session.commit()
                exp_id = exp.id

            self.process = process
            self.is_running = True
            self._stop_requested = False
            self.current_experiment_name = name
            self.current_experiment_id = exp_id

            threading.Thread(
                target=self._pump_output, args=(process, exp_id, bundle_dir, name), daemon=True
            ).start()
            return exp_id

    def stop_experiment(self) -> bool:
        with self.lock:
            if not (self.is_running and self.process):
                return False
            self._stop_requested = True
            process = self.process
            process.terminate()
        threading.Thread(target=self._kill_if_still_running, args=(process,), daemon=True).start()
        return True

    @staticmethod
    def _kill_if_still_running(process: subprocess.Popen) -> None:
        try:
            process.wait(timeout=STOP_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            logger.warning("Runner did not exit after SIGTERM; killing it")
            process.kill()

    def send_input(self, text: str) -> bool:
        with self.lock:
            if not (self.process and self.is_running and self.process.stdin):
                return False
            try:
                self.process.stdin.write((text + "\n").encode())
                self.process.stdin.flush()
            except OSError as e:
                logger.warning("Error sending input: %s", e)
                return False
        self.logs.publish(f"> {text}\n")
        return True

    def clear_logs(self) -> None:
        self.logs.clear()

    def _pump_output(self, process: subprocess.Popen, exp_id: int, bundle_dir: Path, name: str) -> None:
        # Read whatever is available rather than line by line, so prompts that
        # don't end in a newline (e.g. input()) still reach the browser.
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        assert process.stdout is not None
        fd = process.stdout.fileno()
        try:
            while True:
                data = os.read(fd, 4096)
                if not data:
                    break
                self.logs.publish(decoder.decode(data))
            self.logs.publish(decoder.decode(b"", final=True))
        except OSError:
            logger.exception("Error reading runner output")
        finally:
            process.stdout.close()
            return_code = process.wait()
            with self.lock:
                if self._stop_requested:
                    status = "Stopped"
                elif return_code == 0:
                    status = "Completed"
                else:
                    status = "Failed"
                self.logs.publish(f"\n[runner] exited with code {return_code}: {status}\n")
                try:
                    self._record_finish(exp_id, bundle_dir, name, status)
                except Exception:
                    logger.exception("Failed to record run result")
                self.is_running = False
                self.process = None
                self._stop_requested = False

    @staticmethod
    def _record_finish(exp_id: int, bundle_dir: Path, name: str, status: str) -> None:
        with Session(engine) as session:
            exp = session.get(Experiment, exp_id)
            if not exp:
                return
            exp.end_time = datetime.now().timestamp()
            exp.status = status
            log_files_dir = bundle_dir / "log_files"
            attach_log_files(session, exp_id, log_files_dir)
            exp.log_path = find_primary_log(log_files_dir, name) or exp.log_path or ""
            session.add(exp)
            session.commit()


runner_service = RunnerService()
