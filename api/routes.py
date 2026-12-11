import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlmodel import Session, func, or_, select

from models import (
    User,
    Deck,
    Card,
    UserPublic,
    DeckCreate,
    DeckUpdate,
    DeckRead,
    DeckPage,
    CardForm,
)

from database import get_session
from auth import (
    get_api_user,
    require_api_user,
    get_visible_deck,
    get_owned_deck,
    verify_api_csrf,
)

from caching import make_etag, etag_matches
from images import image_alts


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

PAGE_SIZE = 6


@router.get("/decks", response_model=DeckPage)
def list_decks(
    request: Request,
    response: Response,
    page: int = Query(1, ge=1),
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    """Return one page of visible decks with ETag caching."""

    if user is None:
        visible = Deck.is_public == True
    else:
        visible = or_(
            Deck.is_public == True,
            Deck.user_id == user.id,
        )

    total = session.exec(
        select(func.count())
        .select_from(Deck)
        .where(visible)
    ).one()

    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(page, pages)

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

    headers = {
        "ETag": etag,
        "Cache-Control": "private, no-cache",
    }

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


@router.post("/decks", response_model=DeckRead)
def create_deck(
    deck: DeckCreate,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    new_deck = Deck(
        **deck.model_dump(),
        user_id=user.id,
    )

    session.add(new_deck)
    session.commit()
    session.refresh(new_deck)

    return new_deck


@router.put("/decks/{deck_id}", response_model=DeckRead)
def update_deck(
    deck_id: int,
    deck_update: DeckUpdate,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)

    for key, value in deck_update.model_dump(exclude_unset=True).items():
        setattr(deck, key, value)

    session.add(deck)
    session.commit()
    session.refresh(deck)

    return deck


@router.delete("/decks/{deck_id}")
def delete_deck(
    deck_id: int,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = get_owned_deck(deck_id, user, session)

    session.delete(deck)
    session.commit()

    return {"ok": True}


# CARDS

@router.get("/decks/{deck_id}/cards")
def list_deck_cards(
    deck_id: int,
    request: Request,
    response: Response,
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    """Return visible deck cards with ETag caching."""

    # Check permission before calculating or returning the ETag.
    get_visible_deck(deck_id, user, session)

    cards = session.exec(
        select(Card)
        .where(Card.deck_id == deck_id)
        .order_by(Card.id)
    ).all()

    alts = image_alts([card.id for card in cards], session)

    rows = [
        {
            **card.model_dump(),
            "image_url": f"/cards/{card.id}/image" if card.id in alts else None,
            "image_alt": alts.get(card.id),
        }
        for card in cards
    ]

    etag = make_etag(rows)

    headers = {
        "ETag": etag,
        "Cache-Control": "private, no-cache",
    }

    if etag_matches(request, etag):
        return Response(status_code=304, headers=headers)

    response.headers.update(headers)

    return rows


@router.post("/decks/{deck_id}/cards")
def create_card(
    deck_id: int,
    card: CardForm,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    get_owned_deck(deck_id, user, session)

    new_card = Card(
        **card.model_dump(),
        deck_id=deck_id,
    )

    session.add(new_card)
    session.commit()
    session.refresh(new_card)

    return new_card


@router.put("/cards/{card_id}")
def update_card(
    card_id: int,
    card_update: CardForm,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    card = session.get(Card, card_id)

    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    get_owned_deck(card.deck_id, user, session)

    for key, value in card_update.model_dump(exclude_unset=True).items():
        setattr(card, key, value)

    session.add(card)
    session.commit()
    session.refresh(card)

    return card


@router.delete("/cards/{card_id}")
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

    return {"ok": True}
