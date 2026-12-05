"""Configuração dos testes.

SEGURANÇA: os testes apagam dados. Eles só rodam se DATABASE_URL vier do
ambiente e apontar para um banco cujo nome termina em "_test".
"""
import os

import pytest
from sqlalchemy.engine import make_url

_url = os.environ.get("DATABASE_URL", "")
_db_name = make_url(_url).database if _url else None

if not _db_name or not _db_name.endswith("_test"):
    pytest.exit(
        "RECUSADO: DATABASE_URL deve estar no ambiente e apontar para um banco "
        f"terminado em _test (atual: {_db_name!r}). Nada foi executado.",
        returncode=2,
    )

os.environ.setdefault("SECRET_KEY", "chave-somente-para-testes-nao-usar-em-producao")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from tests.helpers import User, register_and_login  # noqa: E402

assert engine.url.database.endswith("_test")


@pytest.fixture(scope="session", autouse=True)
def _schema():
    """Cria o schema com as migrations reais (testa as migrations também)."""
    command.upgrade(Config("alembic.ini"), "head")
    yield


@pytest.fixture(autouse=True)
def _clean_db():
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE transactions, budgets, accounts, categories, users "
                "RESTART IDENTITY CASCADE"
            )
        )
    yield


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def alice(client) -> User:
    return register_and_login(client, "Alice", "alice@exemplo-teste.com")


@pytest.fixture()
def bob(client) -> User:
    return register_and_login(client, "Bob", "bob@exemplo-teste.com")


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    from app.api.v1.auth_routes import login_limiter
    login_limiter.limpar()
    yield


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    from app.api.v1.auth_routes import login_limiter
    login_limiter.limpar()
    yield
