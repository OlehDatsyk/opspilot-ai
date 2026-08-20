"""
OpsPilot AI - Database layer

Uses SQLite through SQLAlchemy. The database file is created
automatically (including the data/ folder) the first time the
application starts, and all tables are created if they do not
already exist. On a brand-new database a small set of demo
records is inserted so the dashboard is not empty on first run.
"""
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "opspilot.db"
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATABASE_PATH}")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(seed_demo_data: bool = True):
    """Create all tables if they don't exist and optionally seed demo data."""
    # Import models so they are registered on Base.metadata before create_all
    from models import task, project, team, meeting, goal, risk, idea  # noqa: F401
    from models import notification, automation_log, ai_log  # noqa: F401

    is_new_db = not DATABASE_PATH.exists() or DATABASE_PATH.stat().st_size == 0

    Base.metadata.create_all(bind=engine)

    if seed_demo_data and is_new_db:
        from database.seed import seed_demo_data as run_seed
        db = SessionLocal()
        try:
            run_seed(db)
        finally:
            db.close()
