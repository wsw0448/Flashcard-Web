"""add deck description

Revision ID: 93279b8a1e77
Revises: fcf3e5330b39
Create Date: 2026-10-04 18:23:55.329044

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '93279b8a1e77'
down_revision: Union[str, Sequence[str], None] = 'fcf3e5330b39'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('card', schema=None) as batch_op:
        batch_op.create_foreign_key(
            batch_op.f('fk_card_deck_id_deck'),
            'deck',
            ['deck_id'],
            ['id']
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('card', schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f('fk_card_deck_id_deck'),
            type_='foreignkey'
        )
