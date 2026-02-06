"""add_new_memory_types

Revision ID: 0c17b30b73f4
Revises: 139d08fba1c4
Create Date: 2026-02-06 08:46:27.261620

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0c17b30b73f4'
down_revision: Union[str, None] = '139d08fba1c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Use op.execute to add values to the existing enum
    # PostgreSQL requires ALTER TYPE to run outside of a transaction block for adding values in some versions/configurations
    # But Alembic runs in a transaction by default.
    # Actually, we can just run them one by one.
    op.execute("COMMIT")
    op.execute("ALTER TYPE memorytype ADD VALUE 'DISCUSSION_THEME'")
    op.execute("ALTER TYPE memorytype ADD VALUE 'RECURRING_DISAGREEMENT'")
    op.execute("ALTER TYPE memorytype ADD VALUE 'AGENT_INTEREST'")


def downgrade() -> None:
    pass
