"""Assistente financeiro: o que vai para a OpenAI e o que volta ao navegador.

A OpenAI é simulada (nada sai da máquina nos testes).
"""
import json
from decimal import Decimal

import httpx
import pytest

from datetime import timedelta

from app.core.clock import hoje_local
from app.core.config import settings
from app.services import assistant_service
from tests.helpers import API, make_account, make_category, make_tx, transfer

CHAVE_FALSA = "sk-chave-falsa-de-teste"


def _resposta_openai(texto):
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": texto}}]})


@pytest.fixture()
def openai(monkeypatch):
    """Substitui a chamada à OpenAI e guarda o que seria enviado."""
    enviados = []
    estado = {"resposta": _resposta_openai("Olá da IA"), "erro": None}

    def falso(payload):
        json.dumps(payload)  # o payload precisa ser serializável de verdade
        enviados.append(payload)
        if estado["erro"]:
            raise estado["erro"]
        resposta = estado["resposta"]
        resposta.request = httpx.Request("POST", "https://api.openai.invalido/v1/chat/completions")
        resposta.raise_for_status()
        return resposta

    monkeypatch.setattr(settings, "OPENAI_API_KEY", CHAVE_FALSA)
    monkeypatch.setattr(assistant_service, "_post_to_openai", falso)
    return {"enviados": enviados, "estado": estado}


def _perguntar(client, user, message="Como estão meus gastos?"):
    return client.post(f"{API}/assistant/finance", headers=user.headers,
                       json={"message": message})


def _contexto(enviado):
    """Os dados financeiros que foram no prompt (mensagem de sistema)."""
    texto = next(m["content"] for m in enviado["messages"]
                 if m["content"].startswith("Dados financeiros do usuário:"))
    return json.loads(texto.split("\n", 1)[1])


def test_resposta_da_ia_chega_ao_usuario(client, alice, openai):
    r = _perguntar(client, alice)
    assert r.status_code == 200, r.text
    assert r.json() == {"reply": "Olá da IA"}
    enviado = openai["enviados"][0]
    assert enviado["model"] == settings.OPENAI_MODEL
    assert enviado["messages"][-1] == {"role": "user", "content": "Como estão meus gastos?"}


def test_nao_envia_user_id_email_nem_chave(client, alice, openai):
    _perguntar(client, alice)
    enviado = json.dumps(openai["enviados"][0], ensure_ascii=False)
    assert "user_id" not in enviado
    assert "alice@exemplo-teste.com" not in enviado
    assert CHAVE_FALSA not in enviado


def test_contexto_usa_os_numeros_do_dashboard(client, alice, openai):
    a = make_account(client, alice, "Banco", initial_balance="100.00")["id"]
    b = make_account(client, alice, "Poupança")["id"]
    make_tx(client, alice, a, "1000.00", type="income", status="confirmed")
    make_tx(client, alice, a, "-300.00", type="expense", status="confirmed")
    make_tx(client, alice, a, "9999.00", type="income", status="pending")      # R1: fora
    assert transfer(client, alice, a, b, "200.00").status_code == 201          # R2: fora

    _perguntar(client, alice)
    dados = _contexto(openai["enviados"][0])

    assert dados["acumulado"] == {"receitas": "1000.00", "despesas": "300.00", "resultado": "700.00"}
    assert dados["mes_atual"]["resultado"] == "700.00"
    saldos = {c["nome"]: Decimal(c["saldo_atual"]) for c in dados["contas"]}
    assert saldos == {"Banco": Decimal("600.00"), "Poupança": Decimal("200.00")}


def test_contexto_tem_categorias_do_mes_atual_e_anterior(client, alice, bob, openai):
    hoje = hoje_local()
    mes_passado = hoje.replace(day=1) - timedelta(days=1)
    a = make_account(client, alice, "Banco")["id"]
    b = make_account(client, alice, "Poupança")["id"]
    moradia = make_category(client, alice, "Moradia")["id"]
    salario = make_category(client, alice, "Salário", type="income")["id"]

    make_tx(client, alice, a, "-1500.00", status="confirmed", category_id=moradia,
            description="Aluguel apto 42 - Sr. Fulano")
    make_tx(client, alice, a, "-1400.00", status="confirmed", category_id=moradia,
            day=mes_passado)
    make_tx(client, alice, a, "-999.00", status="pending", category_id=moradia)   # R1: fora
    make_tx(client, alice, a, "5000.00", type="income", status="confirmed", category_id=salario)
    assert transfer(client, alice, a, b, "300.00").status_code == 201             # R2: fora
    outra = make_account(client, bob, "Bob")["id"]
    make_tx(client, bob, outra, "-77.00", status="confirmed")                     # outro usuário

    _perguntar(client, alice, "Quanto paguei de aluguel este mês?")
    enviado = openai["enviados"][0]
    cat = _contexto(enviado)["categorias"]

    assert cat["mes_atual"]["referencia"] == f"{hoje:%Y-%m}"
    assert cat["mes_atual"]["despesas"] == [{"categoria": "Moradia", "total": "1500.00"}]
    assert cat["mes_atual"]["receitas"] == [{"categoria": "Salário", "total": "5000.00"}]
    assert cat["mes_anterior"]["referencia"] == f"{mes_passado:%Y-%m}"
    assert cat["mes_anterior"]["despesas"] == [{"categoria": "Moradia", "total": "1400.00"}]
    assert cat["mes_anterior"]["receitas"] == []
    # Agregado por categoria: descrições de transações não saem do sistema.
    assert "Fulano" not in json.dumps(enviado, ensure_ascii=False)


@pytest.mark.parametrize("ref, anterior", [("2026-12", "2026-11"), ("2027-01", "2026-12")])
def test_mes_anterior(ref, anterior):
    assert assistant_service._mes_anterior(ref) == anterior


def test_contexto_nao_mistura_usuarios(client, alice, bob, openai):
    acc = make_account(client, bob, "Conta do Bob")["id"]
    make_tx(client, bob, acc, "5000.00", type="income", status="confirmed")
    _perguntar(client, alice)
    dados = _contexto(openai["enviados"][0])
    assert dados["contas"] == []
    assert dados["acumulado"]["receitas"] == "0.00"


def test_conta_arquivada_fica_fora_do_contexto(client, alice, openai):
    acc = make_account(client, alice, "Antiga")["id"]
    make_tx(client, alice, acc, "-10.00", status="confirmed")
    client.delete(f"{API}/accounts/{acc}", headers=alice.headers)
    _perguntar(client, alice)
    assert _contexto(openai["enviados"][0])["contas"] == []


@pytest.mark.parametrize("erro", [
    httpx.ConnectError("conexão recusada em https://api.openai.invalido"),
    httpx.ReadTimeout("timeout"),
])
def test_falha_de_rede_nao_vaza_detalhes(client, alice, openai, erro):
    openai["estado"]["erro"] = erro
    r = _perguntar(client, alice)
    assert r.status_code == 502
    assert "openai.invalido" not in r.text
    assert "debug" not in r.text


@pytest.mark.parametrize("codigo", [401, 429, 500])
def test_erro_http_da_openai_nao_vaza_corpo(client, alice, openai, codigo):
    openai["estado"]["resposta"] = httpx.Response(
        codigo, json={"error": {"message": "Incorrect API key provided: sk-chave..."}}
    )
    r = _perguntar(client, alice)
    assert r.status_code == 502
    assert "API key" not in r.text and "sk-" not in r.text


def test_resposta_sem_conteudo(client, alice, openai):
    openai["estado"]["resposta"] = httpx.Response(200, json={"choices": []})
    r = _perguntar(client, alice)
    assert r.status_code == 200
    assert r.json()["reply"] == "O assistente não enviou resposta."


def test_sem_chave_configurada(client, alice, monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    r = _perguntar(client, alice)
    assert r.status_code == 503
    assert r.json()["detail"] == "O assistente não está configurado."


@pytest.mark.parametrize("message", ["", "   ", "x" * 2001])
def test_pergunta_invalida(client, alice, openai, message):
    assert _perguntar(client, alice, message).status_code == 422
    assert openai["enviados"] == []


def test_exige_login(client, openai):
    r = client.post(f"{API}/assistant/finance", json={"message": "oi"})
    assert r.status_code == 401
    assert openai["enviados"] == []


def test_requisicao_http_para_a_openai(monkeypatch):
    """Formato real da chamada (sem rede): URL, chave no cabeçalho, timeout."""
    capturado = {}

    def post_falso(url, headers, json, timeout):
        capturado.update(url=url, headers=headers, json=json, timeout=timeout)
        return httpx.Response(200, json={}, request=httpx.Request("POST", url))

    monkeypatch.setattr(settings, "OPENAI_API_KEY", CHAVE_FALSA)
    monkeypatch.setattr(settings, "OPENAI_BASE_URL", "https://api.openai.com/v1/")
    monkeypatch.setattr(assistant_service.httpx, "post", post_falso)

    assistant_service._post_to_openai({"model": "x", "messages": []})

    assert capturado["url"] == "https://api.openai.com/v1/chat/completions"
    assert capturado["headers"] == {"Authorization": f"Bearer {CHAVE_FALSA}"}
    assert capturado["timeout"] == settings.OPENAI_TIMEOUT_SECONDS
