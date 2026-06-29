"""add_chat_models

Revision ID: 7dd4578905d7
Revises: a1f2b3c4d5e6
Create Date: 2026-06-24 07:45:00.718207

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7dd4578905d7'
down_revision: Union[str, Sequence[str], None] = 'a1f2b3c4d5e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    from sqlalchemy.dialects.postgresql import ENUM
    deal_status_enum = ENUM('OPEN', 'NEGOTIATING', 'COMPLETED', 'CANCELLED', name='deal_status', create_type=False)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE deal_status AS ENUM ('OPEN', 'NEGOTIATING', 'COMPLETED', 'CANCELLED');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.create_table(
        'conversations',
        sa.Column('conversation_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('property_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('buyer_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('owner_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('deal_status', deal_status_enum, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['buyer_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['owner_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['property_id'], ['properties.property_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('conversation_id')
    )

    op.create_table(
        'messages',
        sa.Column('message_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('conversation_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sender_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('file_url', sa.String(length=500), nullable=True),
        sa.Column('file_type', sa.String(length=50), nullable=True),
        sa.Column('is_seen', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.conversation_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sender_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('message_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('messages')
    op.drop_table('conversations')
    sa.Enum(name='deal_status').drop(op.get_bind(), checkfirst=True)
