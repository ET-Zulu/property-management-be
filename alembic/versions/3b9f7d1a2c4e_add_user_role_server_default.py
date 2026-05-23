"""add server default for user.role

Revision ID: 3b9f7d1a2c4e
Revises: 0e0d2f58fbb6
Create Date: 2026-05-23 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "3b9f7d1a2c4e"
down_revision = "0e0d2f58fbb6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "role",
        existing_type=sa.Enum("OWNER", "ADMIN", name="user_role"),
        server_default=sa.text("'OWNER'"),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "role",
        existing_type=sa.Enum("OWNER", "ADMIN", name="user_role"),
        server_default=None,
        existing_nullable=False,
    )
