from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from models import User, Deck, Card, Tag
from database import get_session

router = APIRouter()



@router.get("/users")
def get_users(session: Session = Depends(get_session)):
    return session.exec(select(User)).all()


@router.get("/users/{user_id}")
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


@router.post("/users", status_code=201)
def create_user(user: User, session: Session = Depends(get_session)):
    session.add(user)
    session.commit()
    session.refresh(user)

    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    session.delete(user)
    session.commit()

    return {"deleted": user}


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
