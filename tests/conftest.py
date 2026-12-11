import re

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from database import get_session
from main import app
from models import Deck, User
from pwdlib import PasswordHash


PASSWORD = "password123"
password_hash = PasswordHash.recommended()

@pytest.fixture
def engine():
    """A brand-new, empty database in memory, just for this test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    """A session on the test database, for setting up data."""
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(engine, monkeypatch):
    """A fake browser that talks to the app, which uses the test database."""

    def get_test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session

    # The trivia code opens its own sessions.
    monkeypatch.setattr("realtime.trivia.engine", engine)

    yield TestClient(app)

    app.dependency_overrides.clear()


@pytest.fixture
def make_user(session):
    """make_user("ada") adds a user called ada."""

    def _make_user(name):
        user = User(
            username=name,
            email=f"{name}@example.com",
	    password_hash=password_hash.hash(PASSWORD),
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    return _make_user


@pytest.fixture
def make_deck(session):
    """make_deck(owner, "Title") adds a public deck."""

    def _make_deck(owner, title, is_public=True):
        deck = Deck(
            title=title,
            is_public=is_public,
            user_id=owner.id,
        )
        session.add(deck)
        session.commit()
        session.refresh(deck)
        return deck

    return _make_deck


@pytest.fixture
def log_in(client):
    """log_in(user) logs the client in through the real login form."""

    def _log_in(user):
        response = client.post(
            "/login",
            data={
                "email": user.email,
                "password": PASSWORD,
            },
            headers={
                "Origin": "http://testserver",
            },
            follow_redirects=False,
        )
        assert response.status_code == 303, "login failed"

    return _log_in
