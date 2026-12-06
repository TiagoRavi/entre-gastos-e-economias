"""Assistente financeiro: o que vai para o n8n e o que volta ao navegador.

O n8n é simulado (nada sai da máquina nos testes).
"""
import json
from decimal import Decimal

import httpx
import pytest

from app.services import assistant_service
from tests.helpers import API, make_account, make_tx, transfer

URL_FALSA = "http://n8n.invalido/webhook/segredo-do-webhook"


@pytest.fixture()
def n8n(monkeypatch):
    """Substitui a chamada ao n8n e guarda o que seria enviado."""
    enviados = []
    estado = {"resposta": httpx.Response(200, json={"reply": "Olá do n8n"}), "erro": None}

    def falso(url, payload):
        json.dumps(payload)  # o payload precisa ser serializável de verdade
        enviados.append(payload)
        if estado["erro"]:
            raise estado["erro"]
        resposta = estado["resposta"]
        resposta.request = httpx.Request("POST", url)
        resposta.raise_for_status()
        return resposta

    monkeypatch.setattr(assistant_service, "N8N_WEBHOOK", URL_FALSA)
    monkeypatch.setattr(assistant_service, "_post_to_n8n", falso)
    return {"enviados": enviados, "estado": estado}


def _perguntar(client, user, message="Como estão meus gastos?"):
    return client.post(f"{API}/assistant/finance", headers=user.headers,
                       json={"message": message})


def test_resposta_do_n8n_chega_ao_usuario(client, alice, n8n):
    r = _perguntar(client, alice)
    assert r.status_code == 200, r.text
    assert r.json() == {"reply": "Olá do n8n"}
    assert n8n["enviados"][0]["input"] == "Como estão meus gastos?"


def test_nao_envia_user_id_nem_email(client, alice, n8n):
    _perguntar(client, alice)
    enviado = json.dumps(n8n["enviados"][0])
    assert "user_id" not in enviado
    assert "alice@exemplo-teste.com" not in enviado


def test_resumo_usa_os_numeros_do_dashboard(client, alice, n8n):
    a = make_account(client, alice, "Banco", initial_balance="100.00")["id"]
    b = make_account(client, alice, "Poupança")["id"]
    make_tx(client, alice, a, "1000.00", type="income", status="confirmed")
    make_tx(client, alice, a, "-300.00", type="expense", status="confirmed")
    make_tx(client, alice, a, "9999.00", type="income", status="pending")      # R1: fora
    assert transfer(client, alice, a, b, "200.00").status_code == 201          # R2: fora

    _perguntar(client, alice)
    dados = n8n["enviados"][0]["context"]["financial_data"]

    assert dados["summary"] == {
        "income_total": "1000.00", "expense_total": "300.00", "balance": "700.00",
    }
    assert dados["month"]["result"] == "700.00"
    saldos = {c["name"]: Decimal(c["balance"]) for c in dados["accounts"]}
    assert saldos == {"Banco": Decimal("600.00"), "Poupança": Decimal("200.00")}


def test_resumo_nao_mistura_usuarios(client, alice, bob, n8n):
    acc = make_account(client, bob, "Conta do Bob")["id"]
    make_tx(client, bob, acc, "5000.00", type="income", status="confirmed")
    _perguntar(client, alice)
    dados = n8n["enviados"][0]["context"]["financial_data"]
    assert dados["accounts"] == []
    assert dados["summary"]["income_total"] == "0.00"


def test_conta_arquivada_fica_fora_do_resumo(client, alice, n8n):
    acc = make_account(client, alice, "Antiga")["id"]
    make_tx(client, alice, acc, "-10.00", status="confirmed")
    client.delete(f"{API}/accounts/{acc}", headers=alice.headers)
    _perguntar(client, alice)
    assert n8n["enviados"][0]["context"]["financial_data"]["accounts"] == []


@pytest.mark.parametrize("erro", [
    httpx.ConnectError("conexão recusada em http://n8n.invalido/webhook/segredo-do-webhook"),
    httpx.ReadTimeout("timeout"),
])
def test_falha_de_rede_nao_vaza_detalhes(client, alice, n8n, erro):
    n8n["estado"]["erro"] = erro
    r = _perguntar(client, alice)
    assert r.status_code == 502
    assert "segredo-do-webhook" not in r.text
    assert "debug" not in r.text


def test_erro_http_do_n8n_nao_vaza_corpo(client, alice, n8n):
    n8n["estado"]["resposta"] = httpx.Response(500, text="Traceback interno do n8n")
    r = _perguntar(client, alice)
    assert r.status_code == 502
    assert "Traceback" not in r.text


def test_resposta_vazia_do_n8n(client, alice, n8n):
    n8n["estado"]["resposta"] = httpx.Response(200, text="")
    r = _perguntar(client, alice)
    assert r.status_code == 200
    assert r.json()["reply"] == "O assistente não enviou resposta."


def test_resposta_no_formato_output_content(client, alice, n8n):
    n8n["estado"]["resposta"] = httpx.Response(
        200, json={"output": [{"content": [{"text": "Resposta aninhada"}]}]}
    )
    assert _perguntar(client, alice).json()["reply"] == "Resposta aninhada"


def test_sem_webhook_configurado(client, alice, monkeypatch):
    monkeypatch.setattr(assistant_service, "N8N_WEBHOOK", None)
    r = _perguntar(client, alice)
    assert r.status_code == 503


@pytest.mark.parametrize("message", ["", "   ", "x" * 2001])
def test_pergunta_invalida(client, alice, n8n, message):
    assert _perguntar(client, alice, message).status_code == 422
    assert n8n["enviados"] == []


def test_exige_login(client, n8n):
    r = client.post(f"{API}/assistant/finance", json={"message": "oi"})
    assert r.status_code == 401
    assert n8n["enviados"] == []
