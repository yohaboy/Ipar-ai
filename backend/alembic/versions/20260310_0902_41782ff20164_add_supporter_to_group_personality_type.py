"""add supporter to group personality type

Revision ID: 41782ff20164
Revises: 0c17b30b73f4
Create Date: 2026-03-10 09:02:28.670147

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '41782ff20164'
down_revision: Union[str, None] = '0c17b30b73f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE grouppersonalitytype ADD VALUE 'SUPPORTER';"
    )

def downgrade() -> None:
    pass
