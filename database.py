import os
from sqlmodel import SQLModel, Session, create_engine

sqlite_url = os.environ.get("DATABASE_URL", "sqlite:///flashcards.db")

# Log every SQL statement while developing, but not in production
engine = create_engine(sqlite_url, echo=os.environ.get("APP_ENV") != "production")


def get_session():
    with Session(engine) as session:
        yield session
