"""add withdrawn inquiry status

Revision ID: 0be071a1dc5b
Revises: 7547eaf0b8a4
Create Date: 2026-12-07 02:05:54.587015

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0be071a1dc5b'
down_revision: Union[str, Sequence[str], None] = '7547eaf0b8a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "ALTER TYPE inquiry_status ADD VALUE IF NOT EXISTS 'WITHDRAWN'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
