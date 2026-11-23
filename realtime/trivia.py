# Reads decks and cards for the trivia game.
from sqlmodel import Session, select

from database import engine
from models import Card, Deck


def public_decks() -> list[dict]:
    """Every public deck, as {id, title}, for the deck menu."""
    with Session(engine) as session:
        decks = session.exec(
            select(Deck)
            .where(Deck.is_public == True)
            .order_by(Deck.title)
        ).all()

        return [
            {"id": deck.id, "title": deck.title}
            for deck in decks
        ]


def load_deck(deck_id: int) -> tuple[str, list[dict]] | None:
    """A public deck's title and its cards as questions, or None if it can't be played."""
    with Session(engine) as session:
        deck = session.get(Deck, deck_id)
        if deck is None or not deck.is_public:
            return None

        cards = session.exec(
            select(Card).where(Card.deck_id == deck_id)
        ).all()

        questions = [
            {
                "text": card.front,
                "answer": card.back,
                "points": 100,
            }
            for card in cards
        ]

        return deck.title, questions


def normalize(text: str) -> str:
    """Lowercase and squash runs of spaces."""
    return " ".join(text.lower().split())
