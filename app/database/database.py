
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.models import Base


# Store the database in the user's local application data directory.
APP_DATA_DIR = Path.home() / ".resonance"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = APP_DATA_DIR / "resonance.db"

DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Create the database engine.
engine = create_engine(
    DATABASE_URL,
    echo=False,
)

# Create a reusable database session factory.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def initialize_database():
    """Create all database tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)


def get_session():
    """Provide a new database session."""
    return SessionLocal()
