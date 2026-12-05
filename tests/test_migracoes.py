"""Migrations: ligação dos pares antigos e coerência modelo x banco.

Roda SOMENTE no banco *_test (o conftest recusa qualquer outro).
"""
from datetime import date

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import text

from app.core.database import Base, engine

BASELINE = "8c1249e2fe90"


def test_modelo_igual_ao_banco():
    with engine.connect() as conn:
        diffs = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    assert diffs == []


def _ins(conn, desc, tipo, valor, conta, dia, cat=None, user=1):
    conn.execute(text(
        "INSERT INTO transactions (user_id, account_id, category_id, type, amount, description, date, status) "
        "VALUES (:u, :a, :c, :t, :v, :d, :dia, 'confirmed')"
    ), {"u": user, "a": conta, "c": cat, "t": tipo, "v": valor, "d": desc, "dia": dia})


def test_ligacao_dos_pares_existentes():
    cfg = Config("alembic.ini")
    command.downgrade(cfg, BASELINE)           # banco como era antes do transfer_id
    try:
        d = date(2026, 12, 4)
        with engine.begin() as c:
            c.execute(text("INSERT INTO users (id, name, email, password_hash) VALUES (1, 'U', 'u@x.com', 'h')"))
            for i, nome in [(1, "Nubank"), (2, "Corretora"), (3, "Cartão")]:
                c.execute(text("INSERT INTO accounts (id, user_id, name, type, initial_balance) "
                               "VALUES (:i, 1, :n, 'bank', 0)"), {"i": i, "n": nome})
            # dois pares normais no mesmo dia (valores diferentes)
            _ins(c, "Transferencia Para Corretora", "expense", -200, 1, d)
            _ins(c, "Transferencia Para Corretora", "income", 200, 2, d)
            _ins(c, "Transferencia Para Fatura", "expense", -400, 1, d)
            _ins(c, "Transferencia Para Fatura", "income", 400, 3, d)
            # AMBÍGUO: duas saídas e duas entradas idênticas -> não liga nenhuma
            _ins(c, "Transferencia igual", "expense", -50, 1, d)
            _ins(c, "Transferencia igual", "expense", -50, 1, d)
            _ins(c, "Transferencia igual", "income", 50, 2, d)
            _ins(c, "Transferencia igual", "income", 50, 2, d)
            # transferência sem contrapartida
            _ins(c, "Transferencia sozinha", "expense", -9, 1, d)
            # lançamentos comuns nunca são ligados
            _ins(c, "Mercado", "expense", -30, 1, d)
            _ins(c, "Mercado", "income", 30, 2, d)

        command.upgrade(cfg, "head")

        with engine.connect() as c:
            linhas = c.execute(text(
                "SELECT description, type, amount, transfer_id FROM transactions ORDER BY id")).fetchall()

        por_id = {}
        for desc, tipo, valor, tid in linhas:
            if tid is not None:
                por_id.setdefault(str(tid), []).append((desc, tipo, valor))

        # exatamente 2 pares ligados, cada id com 1 saída + 1 entrada de valores opostos
        assert len(por_id) == 2
        for pontas in por_id.values():
            assert sorted(p[1] for p in pontas) == ["expense", "income"]
            assert pontas[0][2] == -pontas[1][2]
        ligadas = {p[0] for pontas in por_id.values() for p in pontas}
        assert ligadas == {"Transferencia Para Corretora", "Transferencia Para Fatura"}
        # ambíguas, sozinha e comuns continuam sem transfer_id
        sem = [d for d, _, _, tid in linhas if tid is None]
        assert sem.count("Transferencia igual") == 4
        assert "Transferencia sozinha" in sem and sem.count("Mercado") == 2
    finally:
        command.upgrade(cfg, "head")
