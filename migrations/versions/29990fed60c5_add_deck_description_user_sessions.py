
from alembic import op
import sqlalchemy as sa


revision = "29990fed60c5"
down_revision = "cb8bde92f335"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "deck",
        sa.Column("description", sa.String(length=500), nullable=True),
    )

    op.create_table(
        "user_session",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("token", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token"),
    )

    op.create_index(
        "ix_user_session_token",
        "user_session",
        ["token"],
        unique=False,
    )


def downgrade():
    op.drop_index("ix_user_session_token", table_name="user_session")
    op.drop_table("user_session")
    op.drop_column("deck", "description")
