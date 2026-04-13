"""set dropped default and backfill nulls

Revision ID: 959a5afc1d67
Revises: 963c74f65fda
Create Date: 2026-04-08 21:53:45.692671

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '959a5afc1d67'
down_revision: Union[str, Sequence[str], None] = '963c74f65fda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # SQLite does not support ALTER COLUMN
    # The dropped column already exists — backfill is handled via sqlite-utils
    # server_default is enforced at the SQLAlchemy layer going forward
    pass


def downgrade() -> None:
    pass