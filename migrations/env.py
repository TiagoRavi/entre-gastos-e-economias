import logging
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from alembic import context

from app.core.database import engine
from app.models.base import Base

# Registrar todos os models
from app.models.user import User
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.budget import Budget

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

if context.is_offline_mode():
    raise RuntimeError("Modo offline não configurado.")

logging.info("Banco alvo: %s", engine.url.database)

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
