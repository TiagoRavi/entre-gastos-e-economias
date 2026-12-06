"""Segurança para uso multiusuário na internet."""
import secrets

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from tests.helpers import API, PASSWORD

DB = "postgresql+psycopg://u:p@h/finance_test"


def _cadastro(client, senha, email="novo@exemplo-teste.com", nome="Novo"):
    return client.post(
        f"{API}/auth/register", json={"name": nome, "email": email, "password": senha}
    )


def _login(client, email, senha):
    return client.post(f"{API}/auth/login", json={"email": email, "password": senha})


# ---------- senha ----------

@pytest.mark.parametrize("senha", ["curta1", "123456789", "a" * 9])
def test_senha_curta_rejeitada(client, senha):
    assert _cadastro(client, senha).status_code == 422


@pytest.mark.parametrize("senha", ["1234567890", "password123", "aaaaaaaaaaaa"])
def test_senha_fraca_rejeitada(client, senha):
    assert _cadastro(client, senha).status_code == 422


def test_senha_longa_demais_rejeitada(client):
    assert _cadastro(client, "Ab1-" * 30).status_code == 422


def test_senha_boa_aceita(client):
    assert _cadastro(client, "uma frase longa 42").status_code == 200


def test_nome_vazio_rejeitado(client):
    assert _cadastro(client, PASSWORD, nome="   ").status_code == 422


# ---------- login: mensagem única e limite de tentativas ----------

def test_login_mensagem_igual_para_email_inexistente_e_senha_errada(client, alice):
    r1 = _login(client, "alice@exemplo-teste.com", "senha-errada-123")
    r2 = _login(client, "ninguem@exemplo-teste.com", "senha-errada-123")
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json() == {"detail": "E-mail ou senha incorretos."}


def test_cadastro_com_email_repetido_em_portugues(client, alice):
    r = _cadastro(client, "uma-senha-boa-42", email="alice@exemplo-teste.com")
    assert r.status_code == 400
    assert r.json() == {"detail": "Este e-mail já está cadastrado."}


def test_login_bloqueia_apos_tentativas_erradas(client, alice):
    for _ in range(settings.LOGIN_MAX_ATTEMPTS_PER_EMAIL):
        assert _login(client, "alice@exemplo-teste.com", "errada-errada").status_code == 401
    r = _login(client, "alice@exemplo-teste.com", "errada-errada")
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    # durante o bloqueio, nem a senha certa entra
    assert _login(client, "alice@exemplo-teste.com", PASSWORD).status_code == 429


def test_bloqueio_de_um_email_nao_afeta_outro(client, alice, bob):
    for _ in range(settings.LOGIN_MAX_ATTEMPTS_PER_EMAIL):
        _login(client, "alice@exemplo-teste.com", "errada-errada")
    assert _login(client, "alice@exemplo-teste.com", PASSWORD).status_code == 429
    assert _login(client, "bob@exemplo-teste.com", PASSWORD).status_code == 200


def test_login_certo_zera_o_contador(client, alice):
    n = settings.LOGIN_MAX_ATTEMPTS_PER_EMAIL - 1
    for _ in range(n):
        _login(client, "alice@exemplo-teste.com", "errada-errada")
    assert _login(client, "alice@exemplo-teste.com", PASSWORD).status_code == 200
    for _ in range(n):
        assert _login(client, "alice@exemplo-teste.com", "errada-errada").status_code == 401
    assert _login(client, "alice@exemplo-teste.com", PASSWORD).status_code == 200


# ---------- cadastro ----------

def test_cadastro_pode_ser_desativado(client, monkeypatch):
    monkeypatch.setattr(settings, "REGISTRATION_OPEN", False)
    assert _cadastro(client, PASSWORD).status_code == 403


# ---------- CORS ----------

def test_cors_permite_origem_configurada(client):
    origem = settings.cors_origins_list[0]
    r = client.options(
        f"{API}/accounts/",
        headers={"Origin": origem, "Access-Control-Request-Method": "GET"},
    )
    assert r.headers.get("access-control-allow-origin") == origem


def test_cors_bloqueia_origem_desconhecida(client):
    r = client.options(
        f"{API}/accounts/",
        headers={"Origin": "https://site-malicioso.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in r.headers


# ---------- configuração ----------

def test_producao_recusa_chave_fraca():
    for chave in ["curta", "changeme", "a" * 40, "x" * 10]:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, APP_ENV="production", SECRET_KEY=chave, DATABASE_URL=DB)


def test_producao_aceita_chave_forte():
    s = Settings(_env_file=None, APP_ENV="production",
                 SECRET_KEY=secrets.token_urlsafe(48), DATABASE_URL=DB)
    assert s.is_production


def test_cors_nao_aceita_curinga():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, SECRET_KEY="x" * 40, DATABASE_URL=DB, CORS_ORIGINS="*")
