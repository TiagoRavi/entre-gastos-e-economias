"""Transações: sinal aplicado pelo backend, categoria do mesmo tipo,
limites de tamanho e total na listagem."""
from decimal import Decimal

from app.core.clock import hoje_local
from tests.helpers import API, dec, make_account, make_category, make_tx, transfer

HOJE = hoje_local().isoformat()


def _post(client, user, **campos):
    return client.post(f"{API}/transactions/", headers=user.headers,
                       json={"date": HOJE, **campos})


def test_despesa_positiva_e_gravada_negativa(client, alice):
    acc = make_account(client, alice)["id"]
    r = _post(client, alice, account_id=acc, type="expense", amount="120.50")
    assert r.status_code == 200, r.text
    assert dec(r.json()["amount"]) == Decimal("-120.50")


def test_despesa_ja_negativa_continua_aceita(client, alice):
    acc = make_account(client, alice)["id"]
    r = _post(client, alice, account_id=acc, type="expense", amount="-120.50")
    assert r.status_code == 200, r.text
    assert dec(r.json()["amount"]) == Decimal("-120.50")


def test_editar_aplica_o_sinal(client, alice):
    acc = make_account(client, alice)["id"]
    tx = make_tx(client, alice, acc, "100.00", type="income")
    r = client.put(f"{API}/transactions/{tx['id']}", headers=alice.headers,
                   json={"account_id": acc, "type": "expense", "amount": "80.00", "date": HOJE})
    assert r.status_code == 200, r.text
    assert (r.json()["type"], dec(r.json()["amount"])) == ("expense", Decimal("-80.00"))


def test_receita_negativa_e_recusada(client, alice):
    acc = make_account(client, alice)["id"]
    r = _post(client, alice, account_id=acc, type="income", amount="-5.00")
    assert r.status_code == 400
    assert r.json()["detail"] == "Receitas devem ter valor positivo."


def test_categoria_de_outro_tipo_e_recusada(client, alice):
    acc = make_account(client, alice)["id"]
    salario = make_category(client, alice, "Salário", type="income")["id"]
    mercado = make_category(client, alice, "Mercado")["id"]

    r = _post(client, alice, account_id=acc, type="expense", amount="10.00", category_id=salario)
    assert r.status_code == 400
    assert r.json()["detail"] == "Escolha uma categoria de despesa para esta transação."

    tx = make_tx(client, alice, acc, "-10.00", category_id=mercado)
    r = client.put(f"{API}/transactions/{tx['id']}", headers=alice.headers,
                   json={"account_id": acc, "type": "income", "amount": "10.00",
                         "category_id": mercado, "date": HOJE})
    assert r.status_code == 400
    assert "receita" in r.json()["detail"]


def test_categoria_do_mesmo_tipo_e_sem_categoria_passam(client, alice):
    acc = make_account(client, alice)["id"]
    salario = make_category(client, alice, "Salário", type="income")["id"]
    assert _post(client, alice, account_id=acc, type="income", amount="10",
                 category_id=salario).status_code == 200
    assert _post(client, alice, account_id=acc, type="expense", amount="10").status_code == 200


def test_valor_e_descricao_grandes_viram_422_e_nao_500(client, alice):
    acc = make_account(client, alice)["id"]
    assert _post(client, alice, account_id=acc, type="expense",
                 amount="12345678901.00").status_code == 422
    assert _post(client, alice, account_id=acc, type="expense",
                 amount="1.001").status_code == 422
    assert _post(client, alice, account_id=acc, type="expense", amount="1",
                 description="x" * 256).status_code == 422
    assert _post(client, alice, account_id=acc, type="expense",
                 amount="9999999999.99", description="x" * 255).status_code == 200


def test_status_invalido_e_recusado(client, alice):
    acc = make_account(client, alice)["id"]
    r = _post(client, alice, account_id=acc, type="expense", amount="1", status="pago")
    assert r.status_code == 422


def test_listagem_traz_total_dos_filtros(client, alice):
    acc = make_account(client, alice)["id"]
    for _ in range(3):
        make_tx(client, alice, acc, "-1.00")
    make_tx(client, alice, acc, "5.00", type="income")

    r = client.get(f"{API}/transactions/", headers=alice.headers,
                   params={"limit": 2, "transaction_type": "expense"})
    corpo = r.json()
    assert (corpo["total"], corpo["pages"], len(corpo["items"])) == (3, 2, 2)


def test_mensagens_de_transferencia_em_portugues(client, alice):
    a = make_account(client, alice, "A")["id"]
    b = make_account(client, alice, "B")["id"]
    r = transfer(client, alice, a, a)
    assert r.json()["detail"] == "Escolha contas diferentes para origem e destino."
    r = transfer(client, alice, a, b, "-5")
    assert r.json()["detail"] == "O valor da transferência deve ser maior que zero."
    r = transfer(client, alice, a, 999999)
    assert r.status_code == 404
    assert r.json()["detail"] == "Conta não encontrada."
