"""SQLite database connection."""

import os
from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from core.config import BASE_DIR

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
# Override with CLINIC_DATABASE_URL (e.g. for tests); default: backend/data/clinic.db
DATABASE_URL = os.getenv("CLINIC_DATABASE_URL", f"sqlite:///{DATA_DIR / 'clinic.db'}")

# check_same_thread=False: FastAPI and the voice agent use it from several threads
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def init_db() -> None:
    """Create the tables, and add sample doctors the first time."""
    from dashboard import models  # noqa: F401  (registers the tables)
    from dashboard.seed import seed_if_empty

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        seed_if_empty(session)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    with Session(engine) as session:
        yield session
