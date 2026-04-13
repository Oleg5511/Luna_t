"""create_payment

Revision ID: 4f57a1fc8801
Revises: 111111111111
Create Date: 2026-04-11 02:28:05.891692

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "4f57a1fc8801"
down_revision: Union[str, None] = "111111111111"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "payment",
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False, comment="Сумма"),
        sa.Column("currency", sa.String(), nullable=False, comment="Валюта"),
        sa.Column("description", sa.String(), nullable=True, comment="Описание"),
        sa.Column("meta_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True, comment="Описание"),
        sa.Column("status", sa.String(), nullable=True, comment="Описание"),
        sa.Column("idempotency_key", sa.String(), nullable=True, comment="Описание"),
        sa.Column("webhook_url", sa.String(), nullable=True, comment="Описание"),
        sa.Column("processed_at", sa.TIMESTAMP(), nullable=True, comment="Время завершения обработки"),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="payment",
    )
    op.create_index("idx_payment", "payment", ["id"], unique=False, schema="payment")
    op.create_table(
        "outbox",
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("published_at", sa.TIMESTAMP(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="payment",
    )


def downgrade() -> None:
    op.drop_table("outbox", schema="payment")
    op.drop_index("idx_payment", table_name="payment", schema="payment")
    op.drop_table("payment", schema="payment")
