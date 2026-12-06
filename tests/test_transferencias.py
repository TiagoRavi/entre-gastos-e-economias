"""Transferência = par de transações ligado por transfer_id (regra R2)."""
from decimal import Decimal

from tests.helpers import (
    API, dec, list_accounts, list_tx, make_account, make_tx, transfer,
)


def _saldo(client, user, account_id):
    return dec(next(a for a in list_accounts(client, user) if a["id"] == account_id)["balance"])


def _par(client, user, valor="100.00", descricao="Pix para poupança"):
    a = make_account(client, user, "A", initial_balance="500.00")["id"]
    b = make_account(client, user, "B")["id"]
    r = transfer(client, user, a, b, valor, description=descricao)
    assert r.status_code == 201, r.text
    return a, b, r.json()


def test_nasce_confirmada_e_com_o_mesmo_transfer_id(client, alice):
    a, b, corpo = _par(client, alice)
    tx = list_tx(client, alice)
    assert len(tx) == 2
    assert {t["status"] for t in tx} == {"confirmed"}
    assert {t["transfer_id"] for t in tx} == {corpo["transfer_id"]}
    assert corpo["from_transaction"]["transfer_id"] == corpo["to_transaction"]["transfer_id"]


def test_transferencia_move_o_saldo_entre_as_contas(client, alice):
    a, b, _ = _par(client, alice, "120.00")
    assert _saldo(client, alice, a) == Decimal("380.00")
    assert _saldo(client, alice, b) == Decimal("120.00")


def test_transferencia_nao_entra_em_receita_nem_despesa(client, alice):
    _par(client, alice, descricao="qualquer texto")
    m = client.get(f"{API}/indicators/balance", headers=alice.headers).json()["monthly"]
    assert dec(m["income"]) == 0 and dec(m["expense"]) == 0


def test_despesa_comum_com_a_palavra_transferencia_na_descricao_conta(client, alice):
    """Antes a palavra 'transfer' na descrição escondia despesas de verdade."""
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "-35.00", status="confirmed", description="Taxa de transferência TED")
    m = client.get(f"{API}/indicators/balance", headers=alice.headers).json()["monthly"]
    assert dec(m["expense"]) == Decimal("35.00")


def test_excluir_uma_ponta_exclui_as_duas(client, alice):
    a, b, _ = _par(client, alice)
    ponta = list_tx(client, alice, account_id=b)[0]
    assert client.delete(f"{API}/transactions/{ponta['id']}", headers=alice.headers).status_code == 200
    assert list_tx(client, alice) == []
    assert _saldo(client, alice, a) == Decimal("500.00")


def test_editar_uma_ponta_pela_rota_de_transacao_e_recusado(client, alice):
    a, b, _ = _par(client, alice)
    ponta = list_tx(client, alice, account_id=a)[0]
    r = client.put(
        f"{API}/transactions/{ponta['id']}", headers=alice.headers,
        json={"account_id": a, "type": "expense", "amount": "-1.00", "date": "2026-12-01"},
    )
    assert r.status_code == 400
    assert dec(list_tx(client, alice, account_id=a)[0]["amount"]) == Decimal("-100.00")


def test_editar_a_transferencia_altera_as_duas_pontas(client, alice):
    a, b, corpo = _par(client, alice)
    c = make_account(client, alice, "C")["id"]
    r = client.put(
        f"{API}/transfers/{corpo['transfer_id']}", headers=alice.headers,
        json={"from_account_id": a, "to_account_id": c, "amount": "250.00",
              "date": "2026-11-30", "description": "Ajustada"},
    )
    assert r.status_code == 200, r.text
    tx = list_tx(client, alice)
    assert len(tx) == 2
    saida = next(t for t in tx if t["type"] == "expense")
    entrada = next(t for t in tx if t["type"] == "income")
    assert (saida["account_id"], dec(saida["amount"])) == (a, Decimal("-250.00"))
    assert (entrada["account_id"], dec(entrada["amount"])) == (c, Decimal("250.00"))
    assert saida["date"] == entrada["date"] == "2026-11-30"
    assert saida["description"] == entrada["description"] == "Ajustada"
    assert _saldo(client, alice, b) == Decimal("0.00")


def test_editar_transferencia_com_dados_invalidos(client, alice):
    a, b, corpo = _par(client, alice)
    base = {"from_account_id": a, "to_account_id": b, "date": "2026-12-01"}
    for extra in ({"amount": "0"}, {"amount": "-5"}):
        r = client.put(f"{API}/transfers/{corpo['transfer_id']}", headers=alice.headers, json={**base, **extra})
        assert r.status_code == 400
    r = client.put(f"{API}/transfers/{corpo['transfer_id']}", headers=alice.headers,
                   json={**base, "to_account_id": a, "amount": "10"})
    assert r.status_code == 400


def test_outro_usuario_nao_mexe_na_transferencia(client, alice, bob):
    a, b, corpo = _par(client, alice)
    b_acc = make_account(client, bob, "Bob")["id"]
    b_acc2 = make_account(client, bob, "Bob 2")["id"]

    r = client.put(f"{API}/transfers/{corpo['transfer_id']}", headers=bob.headers,
                   json={"from_account_id": b_acc, "to_account_id": b_acc2,
                         "amount": "1", "date": "2026-12-01"})
    assert r.status_code == 404

    ponta = list_tx(client, alice)[0]
    r = client.delete(f"{API}/transactions/{ponta['id']}", headers=bob.headers)
    assert r.status_code in (403, 404)
    assert len(list_tx(client, alice)) == 2


def test_nao_edita_transferencia_para_conta_alheia(client, alice, bob):
    a, b, corpo = _par(client, alice)
    b_acc = make_account(client, bob, "Bob")["id"]
    r = client.put(f"{API}/transfers/{corpo['transfer_id']}", headers=alice.headers,
                   json={"from_account_id": a, "to_account_id": b_acc,
                         "amount": "10", "date": "2026-12-01"})
    assert r.status_code == 404
    assert len(list_tx(client, alice, account_id=b)) == 1
