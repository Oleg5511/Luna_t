"""CreateCoreSchema

Revision ID: db71ec0e2692
Revises: f7039f390ab0
Create Date: 2024-05-30 11:03:31.509187

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "111111111111"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS payment")


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS payment CASCADE")