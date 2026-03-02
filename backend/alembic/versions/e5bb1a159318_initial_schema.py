"""initial schema

Revision ID: e5bb1a159318
Revises:
Create Date: 2026-02-25 09:35:53.330744

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e5bb1a159318'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('is_admin', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        'books',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('kid_name', sa.String(255), nullable=False),
        sa.Column('kid_age', sa.Integer(), nullable=False),
        sa.Column('kid_gender', sa.String(20), nullable=False, server_default='boy'),
        sa.Column('moral', sa.Enum('kindness', 'honesty', 'courage', 'sharing', 'empathy', 'patience', 'gratitude', 'respect', name='moral'), nullable=False),
        sa.Column('setting', sa.String(255), nullable=True),
        sa.Column('objects', sa.String(500), nullable=True),
        sa.Column('status', sa.Enum('PENDING', 'GENERATING', 'COMPLETED', 'FAILED', name='bookstatus'), nullable=True),
        sa.Column('pdf_url', sa.String(500), nullable=True),
        sa.Column('pipeline_state', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        'book_pages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('book_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('books.id'), nullable=False),
        sa.Column('page_number', sa.Integer(), nullable=False),
        sa.Column('story_text', sa.Text(), nullable=False),
        sa.Column('image_prompt', sa.Text(), nullable=True),
        sa.Column('image_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        'kid_photos',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('book_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('books.id'), nullable=False),
        sa.Column('storage_url', sa.String(500), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('kid_photos')
    op.drop_table('book_pages')
    op.drop_table('books')
    op.drop_table('users')
    op.execute("DROP TYPE IF EXISTS moral")
    op.execute("DROP TYPE IF EXISTS bookstatus")
