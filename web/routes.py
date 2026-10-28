from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session, select

from database import get_session
from models import (User, UserForm, Deck, DeckForm, Tag, Card, CardForm, UserSession)
from auth import get_current_user, require_user, make_csrf_token, verify_csrf, SESSION_COOKIE, SESSION_LENGTH, COOKIE_SECURE
from typing import Optional

from sqlalchemy import text

import secrets
from datetime import datetime
from pwdlib import PasswordHash

router = APIRouter(dependencies=[Depends(get_current_user)])

templates = Jinja2Templates(directory="templates")
templates.env.globals["csrf_token"] = make_csrf_token


@router.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Flashcard App"},
    )


@router.get("/users")
def users_page(
    request: Request,
    session: Session = Depends(get_session),
):
    users = session.exec(select(User)).all()

    return templates.TemplateResponse(
        request=request,
        name="users/list.html",
        context={
            "users": users,
            "active": "users",
        },
    )


@router.get("/users/new")
def new_user_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="users/form.html",
        context={
            "heading": "New user",
            "action": "/users",
            "values": {},
            "errors": {},
            "active": "users",
        },
    )


def collect_errors(exc: ValidationError) -> dict:
    """Turn a Pydantic ValidationError into {field_name: message}."""
    return {err["loc"][0]: err["msg"] for err in exc.errors()}


# Tags

def parse_tags(raw: str) -> list[str]:
    """'python, web , python' -> ['python', 'web']"""
    names = []
    seen = set()

    for chunk in raw.split(","):
        name = chunk.strip()

        if not name or name.lower() in seen:
            continue

        seen.add(name.lower())
        names.append(name)

    return names


def resolve_tags(names: list[str], session: Session) -> list[Tag]:
    """Look each name up, creating the Tag only when it's new."""
    tags = []

    for name in names:
        tag = session.exec(
            select(Tag).where(Tag.name == name)
        ).first()

        if not tag:
            tag = Tag(name=name)

        tags.append(tag)

    return tags


@router.post("/users")
def create_user_page(
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    session: Session = Depends(get_session),
):
    values = {
        "username": username.strip(),
        "email": email.strip(),
    }

    try:
        form = UserForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                "heading": "New user",
                "action": "/users",
                "values": values,
                "errors": collect_errors(exc),
                "active": "users",
            },
            status_code=400,
        )

    taken = session.exec(
        select(User).where(User.email == form.email)
    ).first()

    if taken:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                "heading": "New user",
                "action": "/users",
                "values": values,
                "errors": {
                    "email": "That email is already registered."
                },
                "active": "users",
            },
            status_code=400,
        )

    session.add(
        User(
            username=form.username,
            email=form.email,
        )
    )
    session.commit()

    return RedirectResponse(
        url="/users",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# Edit User

@router.get("/users/{user_id}/edit")
def edit_user_form(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return templates.TemplateResponse(
        request=request,
        name="users/form.html",
        context={
            "heading": f"Edit {user.username}",
            "action": f"/users/{user.id}/edit",
            "values": {
                "username": user.username,
                "email": user.email,
            },
            "errors": {},
            "active": "users",
        },
    )


@router.post("/users/{user_id}/edit")
def update_user_page(
    user_id: int,
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    session: Session = Depends(get_session),
):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    values = {
        "username": username.strip(),
        "email": email.strip(),
    }

    ctx = {
        "heading": f"Edit {user.username}",
        "action": f"/users/{user_id}/edit",
        "values": values,
        "active": "users",
    }

    try:
        form = UserForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                **ctx,
                "errors": collect_errors(exc),
            },
            status_code=400,
        )

    user.username = form.username
    user.email = form.email

    session.add(user)
    session.commit()

    return RedirectResponse(
        url="/users",
        status_code=status.HTTP_303_SEE_OTHER,
    )


# Delete User

@router.post("/users/{user_id}/delete")
def delete_user_page(
    user_id: int,
    session: Session = Depends(get_session),
):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    session.delete(user)
    session.commit()

    return RedirectResponse(
        url="/users",
        status_code=status.HTTP_303_SEE_OTHER,
    )



# Search

DECK_SEARCH = """
    SELECT id, title
    FROM deck
    WHERE (is_public = 1 OR user_id = :user_id)
      AND title LIKE :pattern ESCAPE '!'
    ORDER BY title
"""


def like_pattern(term: str) -> str:
    for ch in "!%_":
        term = term.replace(ch, "!" + ch)
    return f"%{term}%"


@router.get("/search")
def search_page(
    request: Request,
    q: str = "",
    user: Optional[User] = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    q = q.strip()
    decks = []

    if q:
        decks = session.exec(
            text(DECK_SEARCH),
            params={
                "user_id": user.id if user else None,
                "pattern": like_pattern(q),
            },
        ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="decks/search.html",
        context={"q": q, "decks": decks, "active": "search"},
    )



@router.get("/decks")
def decks_page(
    request: Request,
    user: Optional[User] = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    statement = select(Deck)

    if user:
        statement = statement.where(
            (Deck.is_public == True) | (Deck.user_id == user.id)
        )
    else:
        statement = statement.where(Deck.is_public == True)

    decks = session.exec(statement).all()

    return templates.TemplateResponse(
        request=request,
        name="decks/list.html",
        context={
            "decks": decks,
            "active": "decks",
        },
    )


# Deck Detail

@router.get("/decks/new")
def new_deck_form(
    request: Request,
    user: User = Depends(require_user),
):
    return templates.TemplateResponse(
        request=request,
        name="decks/form.html",
        context={
            "heading": "New deck",
            "action": "/decks",
            "values": {},
            "tags": "",
            "errors": {},
            "active": "decks",
        },
    )


@router.get("/decks/{deck_id}")
def deck_detail_page(
    deck_id: int,
    request: Request,
    session: Session = Depends(get_session),
):
    deck = session.get(Deck, deck_id)

    if not deck:
        raise HTTPException(
            status_code=404,
            detail="Deck not found",
        )

    owner = session.get(User, deck.user_id)

    cards = session.exec(
        select(Card).where(Card.deck_id == deck_id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="decks/detail.html",
        context={
            "deck": {
                "id": deck.id,
                "title": deck.title,
                "username": owner.username if owner else "(unknown)",
                "tags": ", ".join(tag.name for tag in deck.tags),
            },
            "cards": [
                {
                    "id": card.id,
                    "front": card.front,
                    "back": card.back,
                }
                for card in cards
            ],
            "active": "decks",
        },
    )


# Card CRUD

@router.get("/decks/{deck_id}/cards/new")
def new_card_form(
    deck_id: int,
    request: Request,
    session: Session = Depends(get_session),
):
    deck = session.get(Deck, deck_id)

    if not deck:
        raise HTTPException(
            status_code=404,
            detail="Deck not found",
        )

    return templates.TemplateResponse(
        request=request,
        name="cards/form.html",
        context={
            "heading": f"New card for {deck.title}",
            "action": f"/decks/{deck_id}/cards",
            "values": {},
            "errors": {},
            "active": "decks",
        },
    )


@router.post("/decks/{deck_id}/cards")
def create_card_page(
    deck_id: int,
    request: Request,
    front: str = Form(""),
    back: str = Form(""),
    session: Session = Depends(get_session),
):
    deck = session.get(Deck, deck_id)

    if not deck:
        raise HTTPException(
            status_code=404,
            detail="Deck not found",
        )

    values = {
        "front": front,
        "back": back,
    }

    try:
        form = CardForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="cards/form.html",
            context={
                "heading": f"New card for {deck.title}",
                "action": f"/decks/{deck_id}/cards",
                "values": values,
                "errors": collect_errors(exc),
                "active": "decks",
            },
            status_code=400,
        )

    card = Card(
        front=form.front,
        back=form.back,
        deck_id=deck_id,
    )

    session.add(card)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/cards/{card_id}/edit")
def edit_card_form(
    card_id: int,
    request: Request,
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(
            status_code=404,
            detail="Card not found",
        )

    return templates.TemplateResponse(
        request=request,
        name="cards/form.html",
        context={
            "heading": "Edit card",
            "action": f"/cards/{card_id}/edit",
            "values": {
                "front": card.front,
                "back": card.back,
            },
            "errors": {},
            "active": "decks",
        },
    )


@router.post("/cards/{card_id}/edit", dependencies=[Depends(verify_csrf)])
def update_card_page(
    card_id: int,
    request: Request,
    front: str = Form(""),
    back: str = Form(""),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(
            status_code=404,
            detail="Card not found",
        )

    deck_id = card.deck_id

    values = {
        "front": front,
        "back": back,
    }

    try:
        form = CardForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="cards/form.html",
            context={
                "heading": "Edit card",
                "action": f"/cards/{card_id}/edit",
                "values": values,
                "errors": collect_errors(exc),
                "active": "decks",
            },
            status_code=400,
        )

    card.front = form.front
    card.back = form.back

    session.add(card)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/cards/{card_id}/delete")
def delete_card_page(
    card_id: int,
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(
            status_code=404,
            detail="Card not found",
        )

    deck_id = card.deck_id

    session.delete(card)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/decks", dependencies=[Depends(verify_csrf)])
def create_deck_page(
    request: Request,
    title: str = Form(""),
    tags: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    values = {
        "title": title,
        "user_id": user.id,
    }

    try:
        form = DeckForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="decks/form.html",
            context={
                "heading": "New deck",
                "action": "/decks",
                "values": values,
                "tags": tags,
                "errors": collect_errors(exc),
                "active": "decks",
            },
            status_code=400,
        )

    deck = Deck(
        title=form.title,
        user_id=user.id,
    )
    deck.tags = resolve_tags(parse_tags(tags), session)

    session.add(deck)
    session.commit()
    session.refresh(deck)

    return RedirectResponse(
        url=f"/decks/{deck.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/decks/{deck_id}/edit")
def edit_deck_form(
    deck_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    deck = session.get(Deck, deck_id)

    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")

    if deck.user_id != user.id:
        raise HTTPException(status_code=403, detail="That isn't your deck")

    return templates.TemplateResponse(
        request=request,
        name="decks/form.html",
        context={
            "heading": "Edit deck",
            "action": f"/decks/{deck_id}/edit",
            "values": {"title": deck.title},
            "tags": ", ".join(tag.name for tag in deck.tags),
            "errors": {},
            "active": "decks",
        },
    )


@router.post("/decks/{deck_id}/edit", dependencies=[Depends(verify_csrf)])
def update_deck_page(
    deck_id: int,
    request: Request,
    title: str = Form(""),
    tags: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    deck = session.get(Deck, deck_id)

    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")

    if deck.user_id != user.id:
        raise HTTPException(status_code=403, detail="That isn't your deck")

    values = {
        "title": title,
        "user_id": user.id,
    }

    try:
        form = DeckForm(**values)

    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="decks/form.html",
            context={
                "heading": "Edit deck",
                "action": f"/decks/{deck_id}/edit",
                "values": values,
                "tags": tags,
                "errors": collect_errors(exc),
                "active": "decks",
            },
            status_code=400,
        )

    deck.title = form.title
    deck.tags = resolve_tags(parse_tags(tags), session)

    session.add(deck)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )




password_hasher = PasswordHash.recommended()


@router.get("/decks")
def decks_page(
    request: Request,
    session: Session = Depends(get_session),
    user: Optional[User] = Depends(get_current_user),
):
    if user is None:
        decks = session.exec(
            select(Deck).where(Deck.is_public == True)
        ).all()
    else:
        decks = session.exec(
            select(Deck).where(
                (Deck.user_id == user.id) | (Deck.is_public == True)
            )
        ).all()

    return templates.TemplateResponse(
        "decks/list.html",
        {"request": request, "decks": decks, "user": user},
    )


@router.get("/login")
def login_form(request: Request):
    if request.state.user is not None:
        return RedirectResponse("/", status_code=303)

    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "error": None},
    )


@router.post("/login", dependencies=[Depends(verify_csrf)])
def login_page(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session),
):
    user = session.exec(
        select(User).where(User.email == email.strip().lower())
    ).first()

    if (
        user is None
        or user.password_hash is None
        or not password_hasher.verify(password, user.password_hash)
    ):
        return templates.TemplateResponse(
            "auth/login.html",
            {"request": request, "error": "Invalid email or password."},
            status_code=400,
        )

    token = secrets.token_urlsafe(32)
    login_session = UserSession(
        token=token,
        user_id=user.id,
        expires_at=datetime.now() + SESSION_LENGTH,
    )
    session.add(login_session)
    session.commit()

    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        max_age=int(SESSION_LENGTH.total_seconds()),
    )
    return response


@router.get("/register")
def register_form(request: Request):
    if request.state.user is not None:
        return RedirectResponse("/", status_code=303)

    return templates.TemplateResponse(
        "auth/register.html",
        {"request": request, "error": None},
    )


@router.post("/register", dependencies=[Depends(verify_csrf)])
def register_page(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session),
):
    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not 8 <= len(password) <= 128:
        return templates.TemplateResponse(
            "auth/register.html",
            {
                "request": request,
                "error": "Enter a username, email, and password of 8–128 characters.",
            },
            status_code=400,
        )

    existing_user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if existing_user is not None:
        return templates.TemplateResponse(
            "auth/register.html",
            {"request": request, "error": "That email is already registered."},
            status_code=400,
        )

    user = User(
        username=username,
        email=email,
        password_hash=password_hasher.hash(password),
    )
    session.add(user)
    session.commit()

    return RedirectResponse("/login", status_code=303)
