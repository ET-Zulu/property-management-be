"""alter password_reset_tokens: rename token to token_hash, add created_at

Revision ID: b2c3d4e5f6a7
Revises: a1f2b3c4d5e6
Create Date: 2026-07-07 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "9301bf7782af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Rename the 'token' column to 'token_hash'
    op.alter_column(
        "password_reset_tokens",
        "token",
        new_column_name="token_hash",
        existing_type=sa.String(length=512),
        existing_nullable=False,
    )

    # Add the 'created_at' column with a server-side default
    op.add_column(
        "password_reset_tokens",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Remove 'created_at' column
    op.drop_column("password_reset_tokens", "created_at")

    # Rename 'token_hash' back to 'token'
    op.alter_column(
        "password_reset_tokens",
        "token_hash",
        new_column_name="token",
        existing_type=sa.String(length=512),
        existing_nullable=False,
    )
