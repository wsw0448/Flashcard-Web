import sqlalchemy as sa

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field as PydanticField
from typing import Optional
from sqlmodel import SQLModel, Field, Relationship
from pydantic import field_validator


SQLModel.metadata.naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    email: str = Field(unique=True)

    created_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={"server_default": sa.func.now()},
    )

    updated_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={
            "server_default": sa.func.now(),
            "onupdate": sa.func.now(),
        },
    )

    password_hash: Optional[str] = Field(default=None)


class DeckTagLink(SQLModel, table=True):
    deck_id: Optional[int] = Field(
        default=None,
        foreign_key="deck.id",
        primary_key=True,
    )
    tag_id: Optional[int] = Field(
        default=None,
        foreign_key="tag.id",
        primary_key=True,
    )


class Deck(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = Field(default=None, max_length=500)

    is_public: bool = Field(
        default=False,
        sa_column_kwargs={"server_default": "0"}
    )

    user_id: int = Field(foreign_key="user.id")
    tags: list["Tag"] = Relationship(
        back_populates="decks", link_model=DeckTagLink
    )

    created_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={"server_default": sa.func.now()},
    )

    updated_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={
            "server_default": sa.func.now(),
            "onupdate": sa.func.now(),
        },
    )


class DeckForm(SQLModel):
    title: str
    user_id: int

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Title is required")

        if len(value) > 100:
            raise ValueError("Title must be 100 characters or fewer")

        return value


class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

    decks: list["Deck"] = Relationship(
        back_populates="tags",
        link_model=DeckTagLink,
    )


class Card(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    front: str
    back: str
    deck_id: int = Field(foreign_key="deck.id")
    image: Optional["CardImage"] = Relationship(cascade_delete=True)

    created_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={"server_default": sa.func.now()},
    )

    updated_at: Optional[datetime] = Field(
        default=None,
        nullable=False,
        sa_column_kwargs={
            "server_default": sa.func.now(),
            "onupdate": sa.func.now(),
        },
    )


class CardImage(SQLModel, table=True):
    """One picture for one card. Its own table, so loading cards never loads pictures."""

    id: Optional[int] = Field(default=None, primary_key=True)
    card_id: int = Field(foreign_key="card.id", unique=True, ondelete="CASCADE")
    content_type: str
    alt: str
    data: bytes


class UserSession(SQLModel, table=True):
    __tablename__ = "user_session"

    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE")
    expires_at: datetime



class UserForm(BaseModel):
    """Validates user input from the HTML form. Not a database table."""

    username: str = PydanticField(min_length=3, max_length=32)
    email: EmailStr


class RegisterForm(UserForm):
    password: str = PydanticField(min_length=8, max_length=128)


class CardForm(BaseModel):
    """Validates card input from the HTML form. Not a database table."""

    front: str = PydanticField(min_length=1)
    back: str = PydanticField(min_length=1)

    @field_validator("front", "back")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field is required")

        return value


class CardRead(BaseModel):
    id: int
    deck_id: int
    front: str
    back: str
    difficulty: int
    image_url: Optional[str] = None  # None when the card has no picture
    image_alt: Optional[str] = None


class UserPublic(BaseModel):
    """What the API may show about any user."""

    id: int
    username: str


class DeckCreate(BaseModel):
    title: str = PydanticField(min_length=1, max_length=100)
    description: Optional[str] = PydanticField(default=None, max_length=500)
    is_public: bool = False


class DeckUpdate(BaseModel):
    """Every field is optional: leave one out (or send null) to keep it."""

    title: Optional[str] = PydanticField(default=None, min_length=1, max_length=100)
    description: Optional[str] = PydanticField(default=None, max_length=500)
    is_public: Optional[bool] = None


class DeckRead(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    is_public: bool
    user_id: int


class DeckPage(BaseModel):
    """One page of the deck list, plus what a client needs to draw a pager."""

    items: list[DeckRead]  # the decks on this page
    page: int              # which page this is, counting from 1
    size: int              # how many decks fit on a page
    pages: int             # how many pages there are in all
    total: int             # how many decks there are in all
