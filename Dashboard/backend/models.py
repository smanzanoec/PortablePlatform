from typing import Any, Dict, List, Optional

from sqlalchemy import Index
from sqlmodel import Field, SQLModel


class ExperimentBase(SQLModel):
    # Not unique: the same experiment name can be run many times.
    name: str = Field(index=True)
    start_time: float
    end_time: Optional[float] = None
    project_path: str
    # Running | Completed | Failed | Stopped | Interrupted
    status: str
    log_path: str


class Experiment(ExperimentBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


class ExperimentFileBase(SQLModel):
    experiment_id: int = Field(foreign_key="experiment.id")
    file_type: str
    file_path: str


class ExperimentFile(ExperimentFileBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


class RecipeBase(SQLModel):
    directory: str
    xdl_file: str
    json_file: str
    name: str


class Recipe(RecipeBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    __table_args__ = (Index("uq_recipe_files", "directory", "xdl_file", "json_file", unique=True),)


class SuppressedRecipe(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    directory: str
    xdl_file: str
    json_file: str


class RunRequest(SQLModel):
    xdl_path: str
    json_path: str
    experiment_name: str
    simulation: Optional[bool] = None


# Device Management Requests
class CreateDeviceRequest(SQLModel):
    device_type: str
    name: str
    args: Dict[str, Any]


class ExecuteCommandRequest(SQLModel):
    device_name: str
    command: str
    args: Dict[str, Any]


class DisconnectRequest(SQLModel):
    device_name: str


class GraphExtractRequest(SQLModel):
    file_path: str


class XDLInitRequest(SQLModel):
    graph_file: str
    experiment_name: str
    simulation: Optional[bool] = None


class XDLExecuteRequest(SQLModel):
    command: str
    args: Dict[str, Any]


class GenerateRequest(SQLModel):
    name: str
    steps: List[Dict[str, Any]]
    reagents: List[Dict[str, Any]]


class SaveGraphRequest(SQLModel):
    file_path: str
    content: Dict[str, Any]


class SaveFileRequest(SQLModel):
    file_path: str
    content: str
