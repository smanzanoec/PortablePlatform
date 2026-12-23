import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .database import create_db_and_tables
from .routers import experiments, files, recipes, runner, xdl
from .routers.devices import chemputer_router, serial_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("bbot")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_db_and_tables()
    logger.info("Python %s at %s", sys.version.split()[0], sys.executable)
    logger.info("Runner Python: %s", config.RUNNER_PYTHON)
    logger.info("Data folders: %s", ", ".join(str(r) for r in config.data_roots()))
    legacy = config.BACKEND_DIR / "GeneratedExperiments"
    if legacy.is_dir() and legacy != config.GENERATED_DIR:
        logger.warning("Found recipes in %s; move them to %s to keep using them.", legacy, config.GENERATED_DIR)
    yield


app = FastAPI(title="BaristaBot Dashboard API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    experiments.router,
    recipes.router,
    files.router,
    runner.router,
    xdl.router,
    serial_router,
    chemputer_router,
):
    app.include_router(router)
