from sqlmodel import SQLModel, Session, create_engine
import os

DB_FILE = os.getenv("RASQAL_DB", "rasqal_new.db")
SQLITE_URL = f"sqlite:///{DB_FILE}"
engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})

def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)

def get_session():
    """FastAPI dependency that yields a DB session."""
    with Session(engine) as session:
        yield session
