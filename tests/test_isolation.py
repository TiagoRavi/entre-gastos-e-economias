"""Um usuário nunca pode ler nem alterar dados de outro.

Aceita 403 ou 404 (hoje o sistema mistura os dois; o alvo é padronizar em 404).
"""
import pytest

from tests.helpers import (
    API, list_accounts, list_tx, make_account, make_category, make_tx, transfer,
)

DENIED = (403, 404)


@pytest.fixture()
def world(client, alice, bob):
    """Alice tem dados; Bob tem só uma conta própria."""
    a_acc = make_account(client, alice, "Alice conta", initial_balance="100.00")
    a_cat = make_category(client, alice, "Alice cat")
    a_tx = make_tx(client, alice, a_acc["id"], "-10.00", category_id=a_cat["id"])
    b_acc = make_account(client, bob, "Bob conta")
    return {"a_acc": a_acc, "a_cat": a_cat, "a_tx": a_tx, "b_acc": b_acc}


def _alice_intact(client, alice, world):
    assert world["a_acc"]["id"] in [a["id"] for a in list_accounts(client, alice)]
    txs = list_tx(client, alice)
    assert len(txs) == 1 and txs[0]["status"] == "pending"
    assert float(txs[0]["amount"]) == -10.0


def test_listagens_nao_vazam(client, alice, bob, world):
    r = client.get(f"{API}/accounts/", headers=bob.headers)
    assert [a["id"] for a in r.json()] == [world["b_acc"]["id"]]
    assert list_tx(client, bob) == []
    assert list_tx(client, bob, account_id=world["a_acc"]["id"]) == []
    assert client.get(f"{API}/categories/", headers=bob.headers).json() == []


def test_nao_exclui_conta_alheia(client, alice, bob, world):
    r = client.delete(f"{API}/accounts/{world['a_acc']['id']}", headers=bob.headers)
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)


def test_nao_cria_transacao_em_conta_alheia(client, alice, bob, world):
    r = client.post(
        f"{API}/transactions/",
        headers=bob.headers,
        json={"account_id": world["a_acc"]["id"], "type": "expense",
              "amount": "-5.00", "date": "2026-12-01"},
    )
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)


def test_nao_usa_categoria_alheia(client, alice, bob, world):
    r = client.post(
        f"{API}/transactions/",
        headers=bob.headers,
        json={"account_id": world["b_acc"]["id"], "category_id": world["a_cat"]["id"],
              "type": "expense", "amount": "-5.00", "date": "2026-12-01"},
    )
    assert r.status_code in DENIED
    assert list_tx(client, bob) == []


def test_nao_edita_transacao_alheia(client, alice, bob, world):
    r = client.put(
        f"{API}/transactions/{world['a_tx']['id']}",
        headers=bob.headers,
        json={"account_id": world["b_acc"]["id"], "type": "expense",
              "amount": "-999.00", "date": "2026-12-01"},
    )
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)


def test_nao_confirma_transacao_alheia(client, alice, bob, world):
    r = client.patch(f"{API}/transactions/{world['a_tx']['id']}/confirm", headers=bob.headers)
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)


def test_nao_exclui_transacao_alheia(client, alice, bob, world):
    r = client.delete(f"{API}/transactions/{world['a_tx']['id']}", headers=bob.headers)
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)


def test_nao_exclui_categoria_alheia(client, alice, bob, world):
    r = client.delete(f"{API}/categories/{world['a_cat']['id']}", headers=bob.headers)
    assert r.status_code in DENIED
    assert len(client.get(f"{API}/categories/", headers=alice.headers).json()) == 1


@pytest.mark.parametrize("sentido", ["bob_para_alice", "alice_para_bob", "ambas_de_alice"])
def test_transferencia_so_entre_contas_proprias(client, alice, bob, world, sentido):
    a, b = world["a_acc"]["id"], world["b_acc"]["id"]
    if sentido == "bob_para_alice":
        r = transfer(client, bob, b, a)
    elif sentido == "alice_para_bob":
        r = transfer(client, bob, a, b)
    else:
        a2 = make_account(client, alice, "Alice 2")["id"]
        r = transfer(client, bob, a, a2)
    assert r.status_code in DENIED
    _alice_intact(client, alice, world)
    assert list_tx(client, bob) == []


def test_orcamento_com_categoria_alheia(client, alice, bob, world):
    r = client.post(
        f"{API}/budgets/",
        headers=bob.headers,
        json={"category_id": world["a_cat"]["id"], "monthly_limit": "100.00",
              "month": 12, "year": 2026},
    )
    assert r.status_code in DENIED


def test_nao_exclui_orcamento_alheio(client, alice, bob, world):
    r = client.post(
        f"{API}/budgets/",
        headers=alice.headers,
        json={"category_id": world["a_cat"]["id"], "monthly_limit": "100.00",
              "month": 12, "year": 2026},
    )
    assert r.status_code == 201, r.text
    budget_id = r.json()["id"]
    r = client.delete(f"{API}/budgets/{budget_id}", headers=bob.headers)
    assert r.status_code in DENIED
    r = client.get(f"{API}/budgets/", headers=alice.headers, params={"month": "2026-12"})
    assert len(r.json()) == 1


def test_indicadores_nao_misturam_usuarios(client, alice, bob, world):
    make_tx(client, alice, world["a_acc"]["id"], "500.00", type="income", status="confirmed")
    r = client.get(f"{API}/indicators/balance", headers=bob.headers)
    assert r.status_code == 200
    assert float(r.json()["accumulated"]["income"]) == 0.0


@pytest.mark.parametrize("path", [
    "/accounts/", "/categories/", "/transactions/", "/budgets/",
    "/budgets/summary", "/indicators/balance", "/users/me", "/auth/me",
])
def test_exige_autenticacao(client, path):
    assert client.get(f"{API}{path}").status_code == 401


def test_token_invalido(client):
    r = client.get(f"{API}/accounts/", headers={"Authorization": "Bearer lixo"})
    assert r.status_code == 401
