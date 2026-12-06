"""Contas: editar nome/tipo, nomes únicos entre ativas, arquivadas e
reativação, validações e total calculado pela API."""
from decimal import Decimal

from tests.helpers import API, dec, list_accounts, make_account, make_tx


def _criar(client, user, name, type="bank", initial_balance="0.00"):
    return client.post(f"{API}/accounts/", headers=user.headers,
                       json={"name": name, "type": type, "initial_balance": initial_balance})


def _editar(client, user, acc_id, name, type="bank"):
    return client.put(f"{API}/accounts/{acc_id}", headers=user.headers,
                      json={"name": name, "type": type})


def _arquivadas(client, user):
    r = client.get(f"{API}/accounts/archived", headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()


def _arquivar(client, user, name):
    """Cria conta com uma transação e exclui: fica arquivada."""
    acc = make_account(client, user, name, initial_balance="100.00")
    make_tx(client, user, acc["id"], "-30.00", status="confirmed")
    assert client.delete(f"{API}/accounts/{acc['id']}", headers=user.headers).status_code == 200
    return acc


def test_editar_muda_nome_e_tipo_e_mantem_saldo(client, alice):
    acc = make_account(client, alice, "Nubnak", initial_balance="100.00")
    make_tx(client, alice, acc["id"], "-30.00", status="confirmed")

    r = _editar(client, alice, acc["id"], "  Nubank ", type="credit_card")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert (corpo["name"], corpo["type"]) == ("Nubank", "credit_card")
    assert dec(corpo["initial_balance"]) == Decimal("100.00")
    assert dec(corpo["balance"]) == Decimal("70.00")


def test_editar_ignora_saldo_inicial_enviado(client, alice):
    acc = make_account(client, alice, "Banco", initial_balance="100.00")
    r = client.put(f"{API}/accounts/{acc['id']}", headers=alice.headers,
                   json={"name": "Banco", "type": "bank", "initial_balance": "999.00"})
    assert r.status_code == 200, r.text
    assert dec(r.json()["initial_balance"]) == Decimal("100.00")


def test_nome_repetido_entre_ativas_e_recusado(client, alice):
    make_account(client, alice, "Nubank")
    r = _criar(client, alice, " nubank ")
    assert r.status_code == 400
    assert r.json()["detail"] == "Já existe uma conta ativa com esse nome."

    outra = make_account(client, alice, "Inter")["id"]
    assert _editar(client, alice, outra, "NUBANK").status_code == 400


def test_editar_mudando_so_maiusculas_pode(client, alice):
    acc = make_account(client, alice, "nubank")["id"]
    assert _editar(client, alice, acc, "Nubank").status_code == 200


def test_nome_de_conta_arquivada_fica_livre(client, alice):
    _arquivar(client, alice, "Nubank")
    assert _criar(client, alice, "Nubank").status_code == 200


def test_listar_e_reativar_arquivada(client, alice):
    acc = _arquivar(client, alice, "Poupança velha")
    arquivadas = _arquivadas(client, alice)
    assert [(a["id"], dec(a["balance"])) for a in arquivadas] == [(acc["id"], Decimal("70.00"))]
    assert arquivadas[0]["archived_at"] is not None

    r = client.post(f"{API}/accounts/{acc['id']}/unarchive", headers=alice.headers)
    assert r.status_code == 200, r.text
    assert r.json()["archived_at"] is None
    assert _arquivadas(client, alice) == []
    assert [a["name"] for a in list_accounts(client, alice)] == ["Poupança velha"]


def test_reativar_exige_nome_livre(client, alice):
    acc = _arquivar(client, alice, "Nubank")
    make_account(client, alice, "nubank")
    r = client.post(f"{API}/accounts/{acc['id']}/unarchive", headers=alice.headers)
    assert r.status_code == 400
    assert len(_arquivadas(client, alice)) == 1


def test_reativar_conta_ativa_ou_alheia_da_404(client, alice, bob):
    ativa = make_account(client, alice, "Ativa")["id"]
    assert client.post(f"{API}/accounts/{ativa}/unarchive", headers=alice.headers).status_code == 404
    acc = _arquivar(client, alice, "Arquivada")
    assert client.post(f"{API}/accounts/{acc['id']}/unarchive", headers=bob.headers).status_code == 404
    assert _arquivadas(client, bob) == []


def test_nao_edita_conta_arquivada_nem_alheia(client, alice, bob):
    acc = _arquivar(client, alice, "Arquivada")
    assert _editar(client, alice, acc["id"], "Outro").status_code == 404
    ativa = make_account(client, alice, "Minha")["id"]
    assert _editar(client, bob, ativa, "Hackeada").status_code == 404
    assert [a["name"] for a in list_accounts(client, alice)] == ["Minha"]


def test_validacoes_de_criacao(client, alice):
    assert _criar(client, alice, "   ").status_code == 422
    assert _criar(client, alice, "x" * 101).status_code == 422
    assert _criar(client, alice, "Conta", type="checking").status_code == 422
    assert _criar(client, alice, "Conta", initial_balance="12345678901.00").status_code == 422
    r = _criar(client, alice, "Cartão", type="credit_card", initial_balance="-250.00")
    assert r.status_code == 200, r.text
    assert dec(r.json()["balance"]) == Decimal("-250.00")


def test_resumo_traz_contas_e_total(client, alice, bob):
    a = make_account(client, alice, "Banco", initial_balance="1000.00")["id"]
    make_account(client, alice, "Cartão", type="credit_card", initial_balance="-250.50")
    make_tx(client, alice, a, "-100.00", status="confirmed")
    make_tx(client, alice, a, "-999.00", status="pending")  # pendente não conta
    _arquivar(client, alice, "Arquivada")                   # arquivada não entra
    make_account(client, bob, "Do Bob", initial_balance="5000.00")

    r = client.get(f"{API}/accounts/summary", headers=alice.headers)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert [c["name"] for c in corpo["accounts"]] == ["Banco", "Cartão"]
    assert isinstance(corpo["total_balance"], str)
    assert dec(corpo["total_balance"]) == Decimal("649.50")


def test_resumo_sem_contas(client, alice):
    r = client.get(f"{API}/accounts/summary", headers=alice.headers).json()
    assert r == {"accounts": [], "total_balance": "0.00"}


def test_excluir_informa_se_arquivou_ou_apagou(client, alice):
    vazia = make_account(client, alice, "Vazia")["id"]
    r = client.delete(f"{API}/accounts/{vazia}", headers=alice.headers)
    assert r.json()["result"] == "deleted"

    usada = make_account(client, alice, "Usada")["id"]
    make_tx(client, alice, usada, "-1.00")
    r = client.delete(f"{API}/accounts/{usada}", headers=alice.headers)
    assert r.json()["result"] == "archived"
