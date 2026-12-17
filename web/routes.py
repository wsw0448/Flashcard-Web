import secrets

from datetime import datetime
from pathlib import Path


from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pwdlib import PasswordHash
from pydantic import ValidationError
from sqlmodel import Session, select

from database import get_session
from models import (User, UserForm, RegisterForm, UserSession, Deck, DeckForm, DeckTagLink, Tag, Card, CardForm, CardImage,)
from auth import (COOKIE_SECURE, SESSION_COOKIE, SESSION_LENGTH, get_current_user, require_user, get_visible_deck, get_owned_deck, same_origin,)
from images import MAX_IMAGE_BYTES, MAX_ALT_LENGTH, image_type, image_alts
from typing import Optional

from caching import static_url, bytes_etag, etag_matches


router = APIRouter(dependencies=[Depends(get_current_user)])
password_hash = PasswordHash.recommended()

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")
templates.env.globals["static_url"] = static_url


# Helpers

def verify_form_origin(request: Request):
    """Reject unsafe form submissions from another origin."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    origin = request.headers.get("origin")
    referer = request.headers.get("referer")

    print("[CSRF DEBUG]", {
        "origin": origin,
        "referer": referer,
        "request_url": str(request.url),
        "scheme": request.url.scheme,
        "netloc": request.url.netloc,
        "host": request.headers.get("host"),
        "x_forwarded_proto": request.headers.get("x-forwarded-proto"),
        "x_forwarded_host": request.headers.get("x-forwarded-host"),
        "sec_fetch_site": request.headers.get("sec-fetch-site"),
    })

    if not same_origin(request):
        raise HTTPException(
            status_code=403,
            detail="Request came from another origin",
        )


def collect_errors(exc: ValidationError) -> dict:
    return {
        err["loc"][0]: err["msg"]
        for err in exc.errors()
    }


def parse_tags(raw: str) -> list[str]:
    """Convert comma-separated tags into unique names."""
    names = []
    seen = set()

    for chunk in raw.split(","):
        name = chunk.strip()
        key = name.lower()

        if name and key not in seen:
            names.append(name)
            seen.add(key)

    return names


def resolve_tags(names: list[str], session: Session) -> list[Tag]:
    tags = []

    for name in names:
        tag = session.exec(
            select(Tag).where(Tag.name == name)
        ).first()

        if tag is None:
            tag = Tag(name=name)
            session.add(tag)
            session.flush()

        tags.append(tag)

    return tags


def create_login_response(user: User, session: Session):
    token = secrets.token_urlsafe(32)

    login = UserSession(
        token=token,
        user_id=user.id,
        expires_at=datetime.now() + SESSION_LENGTH,
    )

    session.add(login)
    session.commit()

    response = RedirectResponse(
        url="/decks",
        status_code=status.HTTP_303_SEE_OTHER,
    )

    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )

    return response


# Home

@router.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Flashcard App", "active": "home"},
    )


# Authentication

@router.get("/register")
def register_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={
            "values": {},
            "errors": {},
            "active": "register",
        },
    )


@router.post("/register", dependencies=[Depends(verify_form_origin)])
def register(
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    session: Session = Depends(get_session),
):
    values = {
        "username": username.strip(),
        "email": email.strip(),
    }

    try:
        form = RegisterForm(
            **values,
            password=password,
        )
    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "values": values,
                "errors": collect_errors(exc),
                "active": "register",
            },
            status_code=400,
        )

    existing = session.exec(
        select(User).where(User.email == str(form.email))
    ).first()

    if existing:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "values": values,
                "errors": {
                    "email": "That email is already registered."
                },
                "active": "register",
            },
            status_code=400,
        )

    user = User(
        username=form.username,
        email=str(form.email),
        password_hash=password_hash.hash(form.password),
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return RedirectResponse(
        url="/login",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/login")
def login_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={
            "values": {},
            "error": None,
            "active": "login",
        },
    )


@router.post("/login", dependencies=[Depends(verify_form_origin)])
def login(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    session: Session = Depends(get_session),
):
    email = email.strip()

    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if (
        user is None
        or user.password_hash is None
        or not password_hash.verify(password, user.password_hash)
    ):
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={
                "values": {"email": email},
                "error": "Invalid email or password.",
                "active": "login",
            },
            status_code=400,
        )

    return create_login_response(user, session)


@router.post("/logout", dependencies=[Depends(verify_form_origin)])
def logout(
    request: Request,
    session: Session = Depends(get_session),
):
    token = request.cookies.get(SESSION_COOKIE)

    if token:
        login = session.exec(
            select(UserSession).where(UserSession.token == token)
        ).first()

        if login:
            session.delete(login)
            session.commit()

    response = RedirectResponse(
        url="/",
        status_code=status.HTTP_303_SEE_OTHER,
    )

    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/",
    )

    return response


# Users

@router.get("/users")
def users_page(
    request: Request,
    user: User = Depends(require_user),
):
    return templates.TemplateResponse(
        request=request,
        name="users/list.html",
        context={
            "users": [user],
            "active": "users",
        },
    )


@router.get("/users/new")
def new_user_form():
    return RedirectResponse(
        url="/register",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/users/{user_id}/edit")
def edit_user_form(
    user_id: int,
    request: Request,
    user: User = Depends(require_user),
):
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Not your account")

    return templates.TemplateResponse(
        request=request,
        name="users/form.html",
        context={
            "heading": "Edit your account",
            "action": f"/users/{user_id}/edit",
            "values": {
                "username": user.username,
                "email": user.email,
            },
            "errors": {},
            "active": "users",
        },
    )


@router.post(
    "/users/{user_id}/edit",
    dependencies=[Depends(verify_form_origin)],
)
def update_user_page(
    user_id: int,
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Not your account")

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
                "heading": "Edit your account",
                "action": f"/users/{user_id}/edit",
                "values": values,
                "errors": collect_errors(exc),
                "active": "users",
            },
            status_code=400,
        )

    duplicate = session.exec(
        select(User).where(
            User.email == str(form.email),
            User.id != user.id,
        )
    ).first()

    if duplicate:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                "heading": "Edit your account",
                "action": f"/users/{user_id}/edit",
                "values": values,
                "errors": {"email": "That email is already registered."},
                "active": "users",
            },
            status_code=400,
        )

    user.username = form.username
    user.email = str(form.email)

    session.add(user)
    session.commit()

    return RedirectResponse(
        url="/users",
        status_code=status.HTTP_303_SEE_OTHER,
    )

@router.post(
    "/users/{user_id}/delete",
    dependencies=[Depends(verify_form_origin)],
)
def delete_user_page(
    user_id: int,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Not your account")

    owned_decks = session.exec(
        select(Deck).where(Deck.user_id == user.id)
    ).all()

    if owned_decks:
        raise HTTPException(
            status_code=409,
            detail="Delete your decks before deleting your account.",
        )

    sessions = session.exec(
        select(UserSession).where(UserSession.user_id == user.id)
    ).all()

    for login in sessions:
        session.delete(login)

    session.delete(user)
    session.commit()

    response = RedirectResponse(
        url="/",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


# Decks
@router.get("/decks")
def decks_page(request: Request):
    """The deck list. The page arrives empty; app.js fills it from GET /api/decks."""
    return templates.TemplateResponse(
        request=request,
        name="decks/browse.html",
        context={"active": "decks"},
    )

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
            "errors": {},
            "active": "decks",
        },
    )


@router.post("/decks", dependencies=[Depends(verify_form_origin)])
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

    deck.tags = resolve_tags(parse_tags(tags), session)

    session.add(deck)
    session.commit()
    session.refresh(deck)

    return RedirectResponse(
        url=f"/decks/{deck.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/decks/{deck_id}")
def deck_detail_page(
    deck_id: int,
    request: Request,
    user: User | None = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    deck = get_visible_deck(deck_id, user, session)
    owner = session.get(User, deck.user_id)

    cards = session.exec(select(Card).where(Card.deck_id == deck_id)).all()
    alts = image_alts([card.id for card in cards], session)

    is_owner = user is not None and user.id == deck.user_id

    return templates.TemplateResponse(
        request=request,
        name="decks/detail.html",
        context={
            "deck": {
                "id": deck.id,
                "title": deck.title,
                "description": deck.description,
                "username": owner.username if owner else "(unknown)",
                "tags": ", ".join(tag.name for tag in deck.tags),
            },
            "cards": cards,
	    "cards": [{"id": card.id, "front": card.front, "back": card.back, "image_alt": alts.get(card.id),} for card in cards],
            "is_owner": is_owner,
            "active": "decks",
        },
    )


# ====================================
# CARD PICTURES
# ====================================
def image_page(
    request: Request,
    card: Card,
    session: Session,
    error: str = "",
    alt: Optional[str] = None,
    status_code: int = 200,
):
    """The page where a card's owner adds, replaces or removes its picture."""
    picture = card.image
    image_alt = picture.alt if picture else None  # None when there's no picture
    return templates.TemplateResponse(
        request=request,
        name="cards/image.html",
        context={
            "card": {"id": card.id, "front": card.front, "deck_id": card.deck_id},
            "image_alt": image_alt,
            "alt": image_alt if alt is None else alt,
            "error": error,
            "active": "decks",
        },
        status_code=status_code,
    )


@router.get("/cards/{card_id}/image/edit")
def edit_card_image_form(
    card_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = get_owned_card(card_id, user, session)
    return image_page(request, card, session)



@router.post("/cards/{card_id}/image/edit")
def upload_card_image(
    card_id: int,
    request: Request,
    image: Optional[UploadFile] = File(None),
    alt: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = get_owned_card(card_id, user, session)

    # Read the uploaded file
    data = image.file.read(MAX_IMAGE_BYTES + 1) if image else b""
    kind = image_type(data)
    alt = alt.strip()

    # Step 4: check the picture
    error = ""

    if not data:
        error = "Choose a picture to upload."
    elif len(data) > MAX_IMAGE_BYTES:
        error = "That picture is too big. The limit is 2 MB."
    elif kind is None:
        error = "That file isn't a PNG, JPEG, GIF or WebP picture."
    elif not alt or len(alt) > MAX_ALT_LENGTH:
        error = f"Describe the picture in 1 to {MAX_ALT_LENGTH} characters."

    if error:
        return image_page(
            request,
            card,
            session,
            error=error,
            alt=alt,
            status_code=400,
        )


    picture = card.image or CardImage(card_id=card.id)
    picture.data = data
    picture.content_type = kind
    picture.alt = alt

    session.add(picture)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{card.deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/cards/{card_id}/image")
def card_image(
    card_id: int,
    request: Request,
    user: Optional[User] = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    # 404 unless the visitor may see the deck
    get_visible_deck(card.deck_id, user, session)

    picture = card.image
    if picture is None:
        raise HTTPException(status_code=404, detail="This card has no picture")

    etag = bytes_etag(picture.data)

    headers = {
        "ETag": etag,
        "Cache-Control": "private, no-cache",
        "X-Content-Type-Options": "nosniff",
    }

    if etag_matches(request, etag):
        return Response(status_code=304, headers=headers)

    return Response(
        content=picture.data,
        media_type=picture.content_type,
        headers=headers,
    )


@router.post("/cards/{card_id}/image/delete")
def delete_card_image(
    card_id: int,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = get_owned_card(card_id, user, session)
    deck_id = card.deck_id

    if card.image is not None:
        session.delete(card.image)
        session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER
    )


# Study

@router.get("/decks/{deck_id}/study")
def study_deck_page(
    deck_id: int,
    request: Request,
    user: User | None = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    deck = get_visible_deck(deck_id, user, session)

    cards = session.exec(
        select(Card).where(Card.deck_id == deck_id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="decks/study.html",
        context={
            "deck": deck,
            "deck_id": deck.id,
            "cards": cards,
            "active": "decks",
        },
    )


# Cards

@router.get("/decks/{deck_id}/cards/new")
def new_card_form(
    deck_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)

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


@router.post(
    "/decks/{deck_id}/cards",
    dependencies=[Depends(verify_form_origin)],
)
def create_card_page(
    deck_id: int,
    request: Request,
    front: str = Form(""),
    back: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)

    values = {"front": front, "back": back}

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
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    get_owned_deck(card.deck_id, user, session)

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


@router.post(
    "/cards/{card_id}/edit",
    dependencies=[Depends(verify_form_origin)],
)
def update_card_page(
    card_id: int,
    request: Request,
    front: str = Form(""),
    back: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    get_owned_deck(card.deck_id, user, session)
    deck_id = card.deck_id

    values = {"front": front, "back": back}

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


@router.post(
    "/cards/{card_id}/delete",
    dependencies=[Depends(verify_form_origin)],
)
def delete_card_page(
    card_id: int,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    deck_id = card.deck_id
    get_owned_deck(deck_id, user, session)

    session.delete(card)
    session.commit()

    return RedirectResponse(
        url=f"/decks/{deck_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
