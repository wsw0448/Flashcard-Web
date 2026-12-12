# export_decks.py
"""Write your decks and cards from flashcards.db as SQL for your live database.

Run it from your project folder:

    uv run python export_decks.py you@example.com

It writes decks.sql. Open it and read it, then paste it into the query editor of
your Postgres service on Railway. Register on the live site first: the decks go to
the live account with this email. A deck whose title is already in that account is
skipped, so running the SQL twice doesn't make doubles.
"""
import sys

from sqlmodel import Session, select

from database import engine
from models import Card, Deck, User


def sql_value(value):
    """A Python value written as SQL: 'it''s' for text, TRUE, 3, NULL."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return str(value)
    # In SQL text, a ' is written as two of them. That's the only character to change.
    return "'" + str(value).replace("'", "''") + "'"


def values_list(rows):
    """[('a', 1), ('b', 2)] -> the inside of VALUES (...), (...)"""
    return ",\n    ".join("(" + ", ".join(sql_value(v) for v in row) + ")" for row in rows)


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run python export_decks.py YOUR_EMAIL")
    email = sys.argv[1]
    engine.echo = False  # no SQL log for this script

    with Session(engine) as session:
        me = session.exec(select(User).where(User.email == email)).first()
        if me is None:
            sys.exit(f"No user with the email {email} in flashcards.db")
        decks = session.exec(select(Deck).where(Deck.user_id == me.id)).all()
        if not decks:
            sys.exit("You have no decks to copy")

        titles = [deck.title for deck in decks]
        if len(titles) != len(set(titles)):
            sys.exit("Two of your decks have the same title: rename one, then try again")

        deck_rows = [(d.title, d.description, d.is_public) for d in decks]
        card_rows = []
        tag_rows = []
        for deck in decks:
            for card in session.exec(select(Card).where(Card.deck_id == deck.id)).all():
                card_rows.append((deck.title, card.front, card.back))
            for tag in deck.tags:
                tag_rows.append((deck.title, tag.name))

    # One statement: Postgres runs all of it or none of it.
    sql = f"""-- Your decks from flashcards.db, for the live site's account {email}
WITH me AS (
  SELECT id FROM "user" WHERE email = {sql_value(email)}
),
new_decks AS (
  INSERT INTO deck (title, description, is_public, user_id)
  SELECT v.title, v.description, v.is_public, me.id
  FROM me, (VALUES
    {values_list(deck_rows)}
  ) AS v(title, description, is_public)
  WHERE NOT EXISTS (
    SELECT 1 FROM deck WHERE deck.user_id = me.id AND deck.title = v.title
  )
  RETURNING id, title
)"""

    if card_rows:
        sql += f""",
new_cards AS (
  INSERT INTO card (front, back, deck_id)
  SELECT v.front, v.back, new_decks.id
  FROM new_decks JOIN (VALUES
    {values_list(card_rows)}
  ) AS v(deck_title, front, back) ON v.deck_title = new_decks.title
  RETURNING id
)"""

    if tag_rows:
        tag_names = sorted({name for _, name in tag_rows})
        sql += f""",
deck_tags AS (
  SELECT * FROM (VALUES
    {values_list(tag_rows)}
  ) AS v(deck_title, tag_name)
),
new_tags AS (
  INSERT INTO tag (name)
  SELECT v.name FROM (VALUES
    {values_list([(n,) for n in tag_names])}
  ) AS v(name)
  WHERE NOT EXISTS (SELECT 1 FROM tag WHERE tag.name = v.name)
  RETURNING id, name
),
all_tags AS (
  SELECT min(id) AS id, name FROM (
    SELECT id, name FROM tag
    UNION ALL
    SELECT id, name FROM new_tags
  ) AS t
  GROUP BY name
),
new_links AS (
  INSERT INTO decktaglink (deck_id, tag_id)
  SELECT new_decks.id, all_tags.id
  FROM new_decks
  JOIN deck_tags ON deck_tags.deck_title = new_decks.title
  JOIN all_tags ON all_tags.name = deck_tags.tag_name
  RETURNING deck_id
)"""

    cards_count = "(SELECT count(*) FROM new_cards)" if card_rows else "0"
    sql += f"""
SELECT
  (SELECT count(*) FROM me) AS account_found,
  (SELECT count(*) FROM new_decks) AS decks_copied,
  {cards_count} AS cards_copied;
"""

    with open("decks.sql", "w", encoding="utf-8") as f:
        f.write(sql)
    print(f"Wrote decks.sql: {len(deck_rows)} decks, {len(card_rows)} cards, {len(tag_rows)} tags")


if __name__ == "__main__":
    main()
