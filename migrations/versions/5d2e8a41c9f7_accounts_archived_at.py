"""archived_at nas contas: conta com transações é arquivada, não apagada

Revision ID: 5d2e8a41c9f7
Revises: 3a9f1c7d2b64
Create Date: 2026-12-06
"""
from alembic import op
import sqlalchemy as sa

revision = "5d2e8a41c9f7"
down_revision = "3a9f1c7d2b64"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Coluna nula: todas as contas existentes continuam ativas.
    op.add_column(
        "accounts",
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("accounts", "archived_at")
