from pydantic import BaseModel, EmailStr, Field as PydanticField
from typing import Optional
from sqlmodel import SQLModel, Field, Relationship


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    email: str


class DeckTagLink(SQLModel, table=True):
    deck_id: Optional[int] = Field(
        default=None,
        foreign_key="deck.id",
        primary_key=True
    )
    tag_id: Optional[int] = Field(
        default=None,
        foreign_key="tag.id",
        primary_key=True
    )


class Deck(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    user_id: int = Field(foreign_key="user.id")
    tags: list["Tag"] = Relationship(
        back_populates="decks",
        link_model=DeckTagLink
    )


class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    decks: list["Deck"] = Relationship(
        back_populates="tags",
        link_model=DeckTagLink
    )


class Card(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    front: str
    back: str

class UserForm(BaseModel):
    """Validates user input from the HTML form. Not a database table."""

    username: str = PydanticField(min_length=3, max_length=32)
    email: EmailStr
