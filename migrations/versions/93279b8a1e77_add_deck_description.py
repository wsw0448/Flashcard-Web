"""add deck description

Revision ID: 93279b8a1e77
Revises: fcf3e5330b39
Create Date: 2026-10-04 18:23:55.329044
"""

from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = '93279b8a1e77'
down_revision: Union[str, Sequence[str], None] = 'fcf3e5330b39'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No operation: the foreign key already exists in initial_schema."""
    pass


def downgrade() -> None:
    """No operation: preserve the foreign key created by initial_schema."""
    pass
