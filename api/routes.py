from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, or_

from models import (
    User, Deck, Card,
    UserPublic, DeckCreate, DeckUpdate, DeckRead,
)

from database import get_session

from auth import (
    require_user,
    get_api_user,
    require_api_user,
    get_visible_deck,
    get_owned_deck,
    verify_api_csrf,
)


router = APIRouter(dependencies=[Depends(verify_api_csrf)])


@router.get("/users", response_model=list[UserPublic])
def get_users(session: Session = Depends(get_session)):
    return session.exec(select(User)).all()


@router.get("/users/{user_id}", response_model=UserPublic)
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


# Cards
@router.get("/cards")
def get_cards(session: Session = Depends(get_session)):
    return session.exec(select(Card)).all()


@router.get("/cards/{card_id}")
def get_card(card_id: int, session: Session = Depends(get_session)):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    return card


@router.post("/cards", status_code=201)
def create_card(card: Card, session: Session = Depends(get_session)):
    session.add(card)
    session.commit()
    session.refresh(card)

    return card


@router.delete("/cards/{card_id}")
def delete_card(card_id: int, session: Session = Depends(get_session)):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    session.delete(card)
    session.commit()

    return {"deleted": card}



# DECK ROUTES

@router.get("/decks", response_model=list[DeckRead])
def list_decks(
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    if user is None:
        query = select(Deck).where(Deck.is_public == True)
    else:
        query = select(Deck).where(
            or_(Deck.is_public == True, Deck.user_id == user.id)
        )
    return session.exec(query).all()


@router.get("/decks/{deck_id}", response_model=DeckRead)
def read_deck(
    deck_id: int,
    user: Optional[User] = Depends(get_api_user),
    session: Session = Depends(get_session),
):
    return get_visible_deck(deck_id, user, session)


@router.post("/decks", response_model=DeckRead, status_code=201)
def create_deck(
    deck_in: DeckCreate,
    user: User = Depends(require_api_user),
    session: Session = Depends(get_session),
):
    deck = Deck(**deck_in.model_dump(), user_id=user.id)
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

    for field, value in deck_in.model_dump(exclude_none=True).items():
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

    for card in session.exec(select(Card).where(Card.deck_id == deck.id)).all():
        session.delete(card)

    session.delete(deck)
    session.commit()
