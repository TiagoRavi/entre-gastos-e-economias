"""transfer_id nas transações + ligação dos pares de transferência existentes

Revision ID: 3a9f1c7d2b64
Revises: 8c1249e2fe90
Create Date: 2026-12-05
"""
import logging

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "3a9f1c7d2b64"
down_revision = "8c1249e2fe90"
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# Liga cada saída (expense) a UMA entrada (income) quando:
#  mesmo usuário e data, valores opostos, contas diferentes, sem categoria e
#  descrição começando com "transfer". Se houver mais de um candidato para
#  qualquer ponta (ambíguo), NÃO liga: fica sem transfer_id para revisão manual.
BACKFILL = """
WITH cand AS (
    SELECT e.id AS e_id, i.id AS i_id
    FROM transactions e
    JOIN transactions i
      ON i.user_id = e.user_id
     AND i.date = e.date
     AND i.amount = -e.amount
     AND i.account_id <> e.account_id
    WHERE e.type = 'expense' AND i.type = 'income'
      AND e.category_id IS NULL AND i.category_id IS NULL
      AND e.description ILIKE 'transfer%'
      AND i.description ILIKE 'transfer%'
      AND e.transfer_id IS NULL AND i.transfer_id IS NULL
),
unicos AS (
    SELECT e_id, i_id FROM cand
    WHERE e_id IN (SELECT e_id FROM cand GROUP BY e_id HAVING count(*) = 1)
      AND i_id IN (SELECT i_id FROM cand GROUP BY i_id HAVING count(*) = 1)
),
novos AS MATERIALIZED (
    SELECT e_id, i_id, gen_random_uuid() AS tid FROM unicos
)
UPDATE transactions t
SET transfer_id = n.tid
FROM novos n
WHERE t.id IN (n.e_id, n.i_id)
"""


def upgrade() -> None:
    op.add_column(
        "transactions",
        sa.Column("transfer_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index("ix_transactions_transfer_id", "transactions", ["transfer_id"])

    conn = op.get_bind()
    res = conn.execute(sa.text(BACKFILL))
    log.info("transfer_id: %s pontas ligadas (%s pares)", res.rowcount, res.rowcount // 2)

    sobras = conn.execute(
        sa.text(
            "SELECT id, date, amount, left(description, 40) FROM transactions "
            "WHERE description ILIKE 'transfer%' AND transfer_id IS NULL ORDER BY id"
        )
    ).fetchall()
    for linha in sobras:
        log.warning("transferência SEM par automático (revisar à mão): %s", tuple(linha))


def downgrade() -> None:
    op.drop_index("ix_transactions_transfer_id", table_name="transactions")
    op.drop_column("transactions", "transfer_id")
