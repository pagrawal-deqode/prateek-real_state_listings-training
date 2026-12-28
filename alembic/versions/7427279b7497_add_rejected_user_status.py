"""add rejected user status

Revision ID: 7427279b7497
Revises: 6db62ec50974
Create Date: 2026-12-28 01:56:57.766082

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7427279b7497'
down_revision: Union[str, Sequence[str], None] = '6db62ec50974'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "ALTER TYPE user_status ADD VALUE IF NOT EXISTS 'REJECTED'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
