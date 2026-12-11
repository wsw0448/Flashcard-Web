import os
from sqlmodel import SQLModel, Session, create_engine

sqlite_url = os.environ.get("DATABASE_URL", "sqlite:///flashcards.db")
engine = create_engine(sqlite_url, echo=True)

def get_session():
    with Session(engine) as session:
        yield session
