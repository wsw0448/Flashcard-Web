import math

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlmodel import Session, func, or_, select

from models import (
    User, Deck, Card,
    UserPublic, DeckCreate, DeckUpdate, DeckRead, CardForm,
)

from database import get_session
from auth import (
    get_api_user,
    require_api_user,
    get_visible_deck,
    get_owned_deck,
    verify_api_csrf,
)

router = APIRouter(dependencies=[Depends(verify_api_csrf)])


# USERS

@router.get("/users", response_model=list[UserPublic])
def get_users(session: Session = Depends(get_session)):
    return session.exec(select(User)).all()


@router.get("/users/{user_id}", response_model=UserPublic)
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# DECKS

@router.get("/decks", response_model=list[DeckRead])
def list_decks(
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    query = select(Deck)

    if user is None:
        query = query.where(Deck.is_public == True)
    else:
        query = query.where(
            or_(Deck.is_public == True, Deck.user_id == user.id)
        )

    return session.exec(query).all()


PAGE_SIZE = 6

@router.get("/decks", response_model=DeckPage)
def list_decks(
    request: Request,
    response: Response,
    page: int = Query(1, ge=1),
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    """One page of the decks you may see: public ones, plus your own when you're logged in."""
    if user is None:
        visible = Deck.is_public == True
    else:
        visible = or_(Deck.is_public == True, Deck.user_id == user.id)

    total = session.exec(select(func.count()).select_from(Deck).where(visible)).one()
    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(page, pages)  # page 99 of 8 becomes page 8

    decks = session.exec(
        select(Deck)
        .where(visible)
        .order_by(Deck.title, Deck.id)
        .offset((page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE)
    ).all()

    body = {
        "items": [deck.model_dump() for deck in decks],
        "page": page,
        "size": PAGE_SIZE,
        "pages": pages,
        "total": total,
    }

    etag = make_etag(body)
    headers = {"ETag": etag, "Cache-Control": "private, no-cache"}
    if etag_matches(request, etag):
        return Response(status_code=304, headers=headers)

    response.headers.update(headers)
    return body


@router.get("/decks/{deck_id}", response_model=DeckRead)
def read_deck(
    deck_id: int,
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    return get_visible_deck(deck_id, user, session)


@router.get("/decks/{deck_id}/cards")
def list_deck_cards(
    deck_id: int,
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    get_visible_deck(deck_id, user, session)

    return session.exec(
        select(Card)
        .where(Card.deck_id == deck_id)
        .order_by(Card.id)
    ).all()


@router.post("/decks", response_model=DeckRead, status_code=201)
def create_deck(
    deck_in: DeckCreate,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = Deck(
        title=deck_in.title.strip(),
        description=deck_in.description,
        is_public=deck_in.is_public,
        user_id=user.id,
    )

    if not deck.title:
        raise HTTPException(status_code=422, detail="Title is required")

    session.add(deck)
    session.commit()
    session.refresh(deck)
    return deck


@router.patch("/decks/{deck_id}", response_model=DeckRead)
def update_deck(
    deck_id: int,
    deck_in: DeckUpdate,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)


    for field, value in deck_in.model_dump(exclude_unset=True).items():
        if field == "description":
            setattr(deck, field, value)
            continue

        if value is None:
            continue

        if field == "title":
            value = value.strip()

            if not value:
                raise HTTPException(
                    status_code=422,
                    detail="Title is required",
                )

        setattr(deck, field, value)


    session.add(deck)
    session.commit()
    session.refresh(deck)
    return deck


@router.delete("/decks/{deck_id}", status_code=204)
def delete_deck(
    deck_id: int,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)

    cards = session.exec(
        select(Card).where(Card.deck_id == deck.id)
    ).all()

    for card in cards:
        session.delete(card)

    session.delete(deck)
    session.commit()
    return Response(status_code=204)


# CARDS

@router.get("/cards/{card_id}")
def get_card(
    card_id: int,
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    get_visible_deck(card.deck_id, user, session)
    return card


@router.post("/decks/{deck_id}/cards", status_code=201)
def create_card(
    deck_id: int,
    card_in: CardForm,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    get_owned_deck(deck_id, user, session)

    card = Card(
        front=card_in.front.strip(),
        back=card_in.back.strip(),
        deck_id=deck_id,
    )

    if not card.front or not card.back:
        raise HTTPException(
            status_code=422, detail="Front and back are required"
        )

    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@router.delete("/cards/{card_id}", status_code=204)
def delete_card(
    card_id: int,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    get_owned_deck(card.deck_id, user, session)

    session.delete(card)
    session.commit()
    return Response(status_code=204)
