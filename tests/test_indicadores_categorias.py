"""Despesas/receitas por categoria: percentuais com 2 casas, "Sem categoria"
aparece e transferências não entram."""
from decimal import Decimal

from tests.helpers import API, dec, make_account, make_category, make_tx, transfer


def _por_categoria(client, user, path):
    r = client.get(f"{API}/indicators/{path}", headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()["monthly"]


def test_percentuais_com_duas_casas_e_total(client, alice):
    acc = make_account(client, alice)["id"]
    for nome, valor in (("A", "-10.00"), ("B", "-10.00"), ("C", "-10.00")):
        cat = make_category(client, alice, nome)["id"]
        make_tx(client, alice, acc, valor, status="confirmed", category_id=cat)

    dados = _por_categoria(client, alice, "expenses-by-category")
    assert [i["percentage"] for i in dados["items"]] == ["33.33", "33.33", "33.33"]
    assert dec(dados["total"]) == Decimal("30.00")


def test_receitas_percentuais_com_duas_casas(client, alice):
    acc = make_account(client, alice)["id"]
    sal = make_category(client, alice, "Salário", type="income")["id"]
    extra = make_category(client, alice, "Extra", type="income")["id"]
    make_tx(client, alice, acc, "200.00", type="income", status="confirmed", category_id=sal)
    make_tx(client, alice, acc, "100.00", type="income", status="confirmed", category_id=extra)

    dados = _por_categoria(client, alice, "income-by-category")
    assert [(i["category_name"], i["percentage"]) for i in dados["items"]] == [
        ("Salário", "66.67"), ("Extra", "33.33")
    ]


def test_sem_categoria_aparece_e_transferencia_nao(client, alice):
    a = make_account(client, alice, "A", initial_balance="1000.00")["id"]
    b = make_account(client, alice, "B")["id"]
    make_tx(client, alice, a, "-40.00", status="confirmed")  # sem categoria
    transfer(client, alice, a, b, "500.00")

    dados = _por_categoria(client, alice, "expenses-by-category")
    assert [(i["category_name"], dec(i["total"])) for i in dados["items"]] == [
        ("Sem categoria", Decimal("40.00"))
    ]


def test_indicadores_mandam_dinheiro_como_texto_e_nao_float(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "1000.10", type="income", status="confirmed")
    make_tx(client, alice, acc, "-0.30", status="confirmed")

    saldo = client.get(f"{API}/indicators/balance", headers=alice.headers).json()["monthly"]
    assert (saldo["income"], saldo["expense"], saldo["result"]) == ("1000.10", "0.30", "999.80")

    fluxo = client.get(f"{API}/indicators/monthly-cashflow", headers=alice.headers).json()
    assert all(isinstance(m["income"], str) for m in fluxo["accumulated"])
