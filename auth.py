from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, Request, HTTPException, status
from sqlmodel import Session, select

from database import get_session
from models import User, UserSession, Deck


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

    if login is None or login.expires_at < datetime.now():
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


def get_owned_deck(deck_id: int, user: User, session: Session) -> Deck:
    deck = session.get(Deck, deck_id)

    if deck is None:
        raise HTTPException(status_code=404, detail="Deck not found")

    if deck.user_id != user.id:
        if not deck.is_public:
            raise HTTPException(status_code=404, detail="Deck not found")
        raise HTTPException(status_code=403, detail="That isn't your deck")

    return deck
