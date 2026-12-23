import logging

from sqlmodel import Session, SQLModel, create_engine

from . import config

logger = logging.getLogger(__name__)

config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False})


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)
    _migrate_existing_db()


def _migrate_existing_db() -> None:
    """Bring databases created by older versions up to the current schema.

    create_all() only creates missing tables; it never changes existing ones.
    """
    with engine.begin() as conn:
        # Experiment names used to be unique, so re-running an experiment
        # overwrote the earlier run's record. Make the index non-unique.
        for row in conn.exec_driver_sql("PRAGMA index_list('experiment')").fetchall():
            name, unique = row[1], row[2]
            if name == "ix_experiment_name" and unique:
                logger.info("Migrating: experiment.name is no longer unique")
                conn.exec_driver_sql("DROP INDEX ix_experiment_name")
                conn.exec_driver_sql("CREATE INDEX ix_experiment_name ON experiment (name)")

        # Runs that were still 'Running' when the backend stopped can never finish.
        conn.exec_driver_sql("UPDATE experiment SET status = 'Interrupted' WHERE status = 'Running'")

    try:
        with engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_recipe_files ON recipe (directory, xdl_file, json_file)"
            )
    except Exception as e:  # duplicate rows from older versions
        logger.warning("Could not add unique index on recipes (remove duplicate rows and restart): %s", e)


def get_session():
    with Session(engine) as session:
        yield session
