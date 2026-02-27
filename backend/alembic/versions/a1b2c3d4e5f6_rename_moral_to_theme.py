"""rename moral to theme

Revision ID: a1b2c3d4e5f6
Revises: e5bb1a159318
Create Date: 2026-02-27 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'e5bb1a159318'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Note: SQLAlchemy stores enum member NAMES (uppercase) in PostgreSQL,
# not .value (lowercase). The DB enum must use uppercase to match.


def upgrade() -> None:
    # 1. Create the new 'theme' enum type with UPPERCASE values
    #    (SQLAlchemy uses enum .name for DB storage)
    op.execute("""
        CREATE TYPE theme AS ENUM (
            'KINDNESS', 'HONESTY', 'COURAGE', 'SHARING', 'EMPATHY',
            'PATIENCE', 'GRATITUDE', 'RESPECT',
            'ADVENTURE', 'MYSTERY', 'FANTASY', 'SPACE', 'DINOSAURS',
            'PIRATES', 'SUPERHEROES',
            'SCIENCE', 'NATURE', 'ANIMALS', 'FRIENDSHIP', 'CREATIVITY'
        )
    """)

    # 2. Add the new 'theme' column
    op.add_column('books', sa.Column('theme', sa.Enum(
        'KINDNESS', 'HONESTY', 'COURAGE', 'SHARING', 'EMPATHY',
        'PATIENCE', 'GRATITUDE', 'RESPECT',
        'ADVENTURE', 'MYSTERY', 'FANTASY', 'SPACE', 'DINOSAURS',
        'PIRATES', 'SUPERHEROES',
        'SCIENCE', 'NATURE', 'ANIMALS', 'FRIENDSHIP', 'CREATIVITY',
        name='theme',
        create_type=False,
    ), nullable=True))

    # 3. Copy data from moral -> theme (uppercase to match SQLAlchemy convention)
    op.execute("UPDATE books SET theme = UPPER(moral::text)::theme")

    # 4. Make theme NOT NULL now that data is copied
    op.alter_column('books', 'theme', nullable=False)

    # 5. Drop old moral column and enum type
    op.drop_column('books', 'moral')
    op.execute("DROP TYPE IF EXISTS moral")


def downgrade() -> None:
    # 1. Recreate old moral enum (uppercase to match SQLAlchemy)
    op.execute("""
        CREATE TYPE moral AS ENUM (
            'KINDNESS', 'HONESTY', 'COURAGE', 'SHARING',
            'EMPATHY', 'PATIENCE', 'GRATITUDE', 'RESPECT'
        )
    """)

    # 2. Add moral column back
    op.add_column('books', sa.Column('moral', sa.Enum(
        'KINDNESS', 'HONESTY', 'COURAGE', 'SHARING',
        'EMPATHY', 'PATIENCE', 'GRATITUDE', 'RESPECT',
        name='moral',
        create_type=False,
    ), nullable=True))

    # 3. Copy data back (only rows with original moral values will work)
    op.execute("UPDATE books SET moral = theme::text::moral WHERE theme::text IN ('KINDNESS', 'HONESTY', 'COURAGE', 'SHARING', 'EMPATHY', 'PATIENCE', 'GRATITUDE', 'RESPECT')")

    # 4. Default any new-theme rows to 'KINDNESS' for downgrade
    op.execute("UPDATE books SET moral = 'KINDNESS' WHERE moral IS NULL")

    op.alter_column('books', 'moral', nullable=False)

    # 5. Drop theme column and enum
    op.drop_column('books', 'theme')
    op.execute("DROP TYPE IF EXISTS theme")
