"""set updated_at server default on users

Revision ID: 2b4f8c9b1a3c
Revises: 0d1eb6e1631c
Create Date: 2026-05-17 21:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2b4f8c9b1a3c"
down_revision: Union[str, Sequence[str], None] = "001e5362dd5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Fill any existing NULL updated_at values with now()
    op.execute("""
    UPDATE users
    SET updated_at = now()
    WHERE updated_at IS NULL
    """)

    # Set server default to now() and ensure NOT NULL
    op.alter_column(
        "users",
        "updated_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        server_default=sa.text("now()"),
        nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Remove server default but keep NOT NULL as prior migration enforced it
    op.alter_column(
        "users",
        "updated_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        server_default=None,
        nullable=False,
    )
