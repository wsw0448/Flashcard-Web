from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, Request, HTTPException, status
from sqlmodel import Session, select

from database import get_session
from models import User, UserSession, Deck

from urllib.parse import urlparse

SESSION_COOKIE = "session_token"
SESSION_LENGTH = timedelta(days=7)
COOKIE_SECURE = False   # change to True once the site is served over HTTPS


def get_current_user(
    request: Request, session: Session = Depends(get_session)
) -> Optional[User]:
    request.state.user = None

    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None

    login = session.exec(
        select(UserSession).where(UserSession.token == token)
    ).first()

    if login is None:
        return None

    if login.expires_at < datetime.now():
        session.delete(login)
        session.commit()
        return None

    user = session.get(User, login.user_id)
    request.state.user = user
    return user


def require_user(
    user: Optional[User] = Depends(get_current_user)
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return user


def get_visible_deck(deck_id: int, user: Optional[User], session: Session) -> Deck:
    """Return the deck if public or owned by the current user."""
    deck = session.get(Deck, deck_id)

    if deck is None or not (
        deck.is_public or (user is not None and deck.user_id == user.id)
    ):
        raise HTTPException(status_code=404, detail="Deck not found")

    return deck

def get_owned_deck(deck_id: int, user: User, session: Session) -> Deck:
    deck = session.get(Deck, deck_id)

    if deck is None:
        raise HTTPException(status_code=404, detail="Deck not found")

    if deck.user_id != user.id:
        if not deck.is_public:
            raise HTTPException(status_code=404, detail="Deck not found")
        raise HTTPException(status_code=403, detail="That isn't your deck")

    return deck


def get_api_user(
    user: Optional[User] = Depends(get_current_user),
) -> Optional[User]:
    """Return the current user, or None if not logged in."""
    return user


def require_api_user(
    user: Optional[User] = Depends(get_api_user),
) -> User:
    """Require login for API requests."""
    if user is None:
        raise HTTPException(status_code=401, detail="Not logged in")

    return user


# CSRF FOR THE API

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


def has_body(request: Request) -> bool:
    """True when the request carries a body."""
    length = request.headers.get("content-length", "0").strip()
    return length != "0" or "transfer-encoding" in request.headers


def is_json(request: Request) -> bool:
    """True when Content-Type says JSON."""
    media_type = request.headers.get("content-type", "").split(";")[0]
    return media_type.strip().lower() == "application/json"


def same_origin(request: Request) -> bool:
    """Check whether an unsafe request came from this same origin."""
    origin = request.headers.get("origin")

    if origin:
        parsed = urlparse(origin)
        return (
            parsed.scheme == request.url.scheme
            and parsed.netloc == request.url.netloc
        )

    referer = request.headers.get("referer")
    if referer:
        parsed = urlparse(referer)
        return (
            parsed.scheme == request.url.scheme
            and parsed.netloc == request.url.netloc
        )

    return False


def verify_api_csrf(request: Request):
    """Protect API writes against cross-origin requests."""
    if request.method in SAFE_METHODS:
        return

    if not same_origin(request):
        raise HTTPException(
            status_code=403,
            detail="Request came from another origin",
        )

    if request.headers.get("sec-fetch-site") in ("same-site", "cross-site"):
        raise HTTPException(
            status_code=403,
            detail="Request came from another origin",
        )

    if has_body(request) and not is_json(request):
        raise HTTPException(
            status_code=415,
            detail="Send the body as JSON",
        )
