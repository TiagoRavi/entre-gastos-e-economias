"""Indicadores por intervalo de meses (start_month / end_month, inclusive)."""
from datetime import date
from decimal import Decimal

import pytest

from tests.helpers import API, dec, make_account, make_category, make_tx


def _get(client, user, path, **params):
    return client.get(f"{API}/indicators/{path}", headers=user.headers, params=params)


@pytest.fixture
def tres_meses(client, alice):
    """Setembro a janeiro, uma despesa e uma receita por mês."""
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    sal = make_category(client, alice, "Salário", type="income")["id"]
    for dia, gasto, ganho in (
        (date(2026, 9, 30), "-1.00", "10.00"),
        (date(2026, 10, 1), "-100.00", "1000.00"),
        (date(2026, 11, 15), "-200.00", "1000.00"),
        (date(2026, 12, 31), "-300.00", "1000.00"),
        (date(2027, 1, 1), "-5.00", "50.00"),
    ):
        make_tx(client, alice, acc, gasto, status="confirmed", day=dia, category_id=cat)
        make_tx(client, alice, acc, ganho, type="income", status="confirmed", day=dia, category_id=sal)


def test_saldo_soma_o_intervalo_inclusive(client, alice, tres_meses):
    r = _get(client, alice, "balance", start_month="2026-10", end_month="2026-12")
    assert r.status_code == 200, r.text
    dados = r.json()
    assert (dados["start_month"], dados["end_month"], dados["month"]) == ("2026-10", "2026-12", "2026-12")
    m = dados["monthly"]
    assert (dec(m["income"]), dec(m["expense"]), dec(m["result"])) == (
        Decimal("3000.00"), Decimal("600.00"), Decimal("2400.00")
    )
    # acumulado continua sendo tudo
    assert dec(dados["accumulated"]["income"]) == Decimal("3060.00")


def test_categorias_no_intervalo(client, alice, tres_meses):
    despesas = _get(client, alice, "expenses-by-category", start_month="2026-10", end_month="2026-11").json()
    assert dec(despesas["monthly"]["total"]) == Decimal("300.00")

    receitas = _get(client, alice, "income-by-category", start_month="2026-12", end_month="2027-01").json()
    assert dec(receitas["monthly"]["total"]) == Decimal("1050.00")


def test_intervalo_de_um_mes_igual_ao_mes(client, alice, tres_meses):
    por_mes = _get(client, alice, "balance", month="2026-11").json()
    por_intervalo = _get(client, alice, "balance", start_month="2026-11", end_month="2026-11").json()
    assert por_mes == por_intervalo
    assert (por_mes["start_month"], por_mes["end_month"]) == ("2026-11", "2026-11")


@pytest.mark.parametrize(
    "params",
    [
        {"start_month": "2026-12", "end_month": "2026-10"},  # invertido
        {"start_month": "2026-10"},  # falta o final
        {"end_month": "2026-10"},  # falta o inicial
        {"start_month": "2026-13", "end_month": "2026-12"},  # mês inválido
        {"month": "2026-10", "start_month": "2026-10", "end_month": "2026-12"},  # os dois
    ],
)
@pytest.mark.parametrize("path", ["balance", "expenses-by-category", "income-by-category"])
def test_intervalo_invalido_422(client, alice, path, params):
    r = _get(client, alice, path, **params)
    assert r.status_code == 422, r.text
    assert isinstance(r.json()["detail"], str)


def test_intervalo_nao_mistura_usuarios(client, alice, bob, tres_meses):
    dados = _get(client, bob, "balance", start_month="2026-01", end_month="2027-12").json()
    assert dec(dados["monthly"]["income"]) == Decimal("0")
