"""task_status.status_id as int8

Revision ID: 0b1e5cb23e9f
Revises: 3a7d7403cbcd
Create Date: 2026-05-13 17:24:37.171837

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0b1e5cb23e9f'
down_revision: Union[str, Sequence[str], None] = '3a7d7403cbcd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('task_status', 'status_id',
               existing_type=sa.SMALLINT(),
               server_default='1',
               existing_nullable=False,
               schema='fastocr')


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('task_status', 'status_id',
               existing_type=sa.SMALLINT(),
               server_default=None,
               existing_nullable=False,
               schema='fastocr')
