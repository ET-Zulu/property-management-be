"""add buyer role

Revision ID: 9301bf7782af
Revises: 7dd4578905d7
Create Date: 2026-06-29 08:19:21.499522

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9301bf7782af'
down_revision: Union[str, Sequence[str], None] = '7dd4578905d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'BUYER'")


def downgrade() -> None:
    """Downgrade schema."""
    # Postgres doesn't support removing an enum value easily.
    pass
