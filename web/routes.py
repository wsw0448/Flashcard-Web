from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session, select

from database import get_session
from models import User, UserForm, Deck, Tag, Card, CardForm
from auth import COOKIE_SECURE, SESSION_COOKIE, SESSION_LENGTH, get_current_user, require_user, get_owned_deck

router = APIRouter(dependencies=[Depends(get_current_user)])

templates = Jinja2Templates(directory="templates")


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



# Deck List

@router.get("/decks")
def list_decks_page(
    request: Request,
    session: Session = Depends(get_session),
):
    decks = session.exec(select(Deck)).all()

    return templates.TemplateResponse(
        request=request,
        name="decks/list.html",
        context={
            "decks": [
                {
                    "id": deck.id,
                    "title": deck.title,
                }
                for deck in decks
            ],
            "active": "decks",
        },
    )


# Deck Detail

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



# Study Page

@router.get("/decks/{deck_id}/study")
def study_deck_page(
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

    cards = session.exec(
        select(Card).where(Card.deck_id == deck_id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="decks/study.html",
        context={
            "deck": deck,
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


@router.post("/cards/{card_id}/edit")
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



@router.post("/decks")
def create_deck_page(
    request: Request,
    title: str = Form(""),
    tags: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    values = {
        "title": title,
        "tags": tags,
    }

    try:
        form = DeckForm(
            title=title,
            user_id=user.id,
        )
    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="decks/form.html",
            context={
                "heading": "New deck",
                "action": "/decks",
                "values": values,
                "errors": collect_errors(exc),
                "active": "decks",
            },
            status_code=400,
        )

    deck = Deck(
        title=form.title,
        user_id=user.id,
    )

    tag_names = list(
        dict.fromkeys(
            name.strip()
            for name in tags.split(",")
            if name.strip()
        )
    )

    for name in tag_names:
        tag = session.exec(
            select(Tag).where(Tag.name == name)
        ).first()

        if not tag:
            tag = Tag(name=name)
            session.add(tag)
            session.flush()

        deck.tags.append(tag)

    session.add(deck)
    session.commit()
    session.refresh(deck)

    return RedirectResponse(
        url=f"/decks/{deck.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
