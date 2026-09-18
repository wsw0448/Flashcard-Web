from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, SQLModel, create_engine, select

from models import User, Deck, Card, Tag, DeckTagLink

engine = create_engine("sqlite:///flashcards.db")

app = FastAPI()


@app.on_event("startup")
def on_startup():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session



# Users

@app.get("/users")
def get_users(session: Session = Depends(get_session)):
    return session.exec(select(User)).all()


@app.get("/users/{user_id}")
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


@app.post("/users", status_code=201)
def create_user(user: User, session: Session = Depends(get_session)):
    session.add(user)
    session.commit()
    session.refresh(user)

    return user


@app.delete("/users/{user_id}")
def delete_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    session.delete(user)
    session.commit()

    return {"deleted": user}



# Cards


@app.get("/cards")
def get_cards(session: Session = Depends(get_session)):
    return session.exec(select(Card)).all()


@app.get("/cards/{card_id}")
def get_card(card_id: int, session: Session = Depends(get_session)):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    return card


@app.post("/cards", status_code=201)
def create_card(card: Card, session: Session = Depends(get_session)):
    session.add(card)
    session.commit()
    session.refresh(card)

    return card


@app.delete("/cards/{card_id}")
def delete_card(card_id: int, session: Session = Depends(get_session)):
    card = session.get(Card, card_id)

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    session.delete(card)
    session.commit()

    return {"deleted": card}
