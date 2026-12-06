"""R1 em todos os cálculos: confirmada com data futura só conta quando o dia
chegar (indicadores e orçamentos, como já era no saldo das contas)."""
from datetime import date
from decimal import Decimal

import pytest

from app.services import budget_service, indicator_service
from tests.helpers import API, dec, make_account, make_category, make_tx

# "Hoje" fixo, para o teste não depender do dia em que roda
HOJE = date(2026, 3, 15)
DEPOIS = date(2026, 3, 20)  # mesmo mês, ainda não chegou


@pytest.fixture
def hoje_fixo(monkeypatch):
    monkeypatch.setattr(indicator_service, "hoje_local", lambda: HOJE)
    monkeypatch.setattr(budget_service, "hoje_local", lambda: HOJE)


@pytest.fixture
def mercado(client, alice, hoje_fixo):
    """R$ 100 hoje e R$ 40 no dia 20, ambos confirmados; salário só no dia 20."""
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    sal = make_category(client, alice, "Salário", type="income")["id"]
    make_tx(client, alice, acc, "-100.00", status="confirmed", day=HOJE, category_id=cat)
    make_tx(client, alice, acc, "-40.00", status="confirmed", day=DEPOIS, category_id=cat)
    make_tx(client, alice, acc, "3000.00", type="income", status="confirmed", day=DEPOIS, category_id=sal)
    return cat


def _get(client, user, path, **params):
    r = client.get(f"{API}/indicators/{path}", headers=user.headers, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_saldo_do_mes_ignora_confirmada_futura(client, alice, mercado):
    dados = _get(client, alice, "balance", month="2026-03")
    for escopo in ("monthly", "accumulated"):
        assert dec(dados[escopo]["expense"]) == Decimal("100.00")
        assert dec(dados[escopo]["income"]) == Decimal("0")


def test_categorias_ignoram_confirmada_futura(client, alice, mercado):
    despesas = _get(client, alice, "expenses-by-category", month="2026-03")["monthly"]
    assert dec(despesas["total"]) == Decimal("100.00")

    receitas = _get(client, alice, "income-by-category", month="2026-03")["monthly"]
    assert receitas["items"] == []


def test_movimentacao_ignora_confirmada_futura(client, alice, mercado):
    fluxo = _get(client, alice, "monthly-cashflow")["accumulated"]
    marco = next(m for m in fluxo if m["month"] == "2026-03")
    assert (dec(marco["income"]), dec(marco["expense"])) == (Decimal("0"), Decimal("100.00"))


def test_orcamento_ignora_confirmada_futura(client, alice, mercado):
    r = client.post(f"{API}/budgets/", headers=alice.headers,
                    json={"category_id": mercado, "monthly_limit": "500.00", "month": 3, "year": 2026})
    assert r.status_code == 201, r.text

    resumo = client.get(f"{API}/budgets/summary", headers=alice.headers,
                        params={"month": "2026-03"}).json()
    assert dec(resumo["items"][0]["spent"]) == Decimal("100.00")


def test_conta_quando_o_dia_chega(client, alice, mercado, monkeypatch):
    # No dia 20 os dois lançamentos já valem
    monkeypatch.setattr(indicator_service, "hoje_local", lambda: DEPOIS)
    dados = _get(client, alice, "balance", month="2026-03")["monthly"]
    assert (dec(dados["income"]), dec(dados["expense"])) == (Decimal("3000.00"), Decimal("140.00"))


def test_pendente_futura_continua_fora(client, alice, hoje_fixo):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "-70.00", status="pending", day=DEPOIS)
    dados = _get(client, alice, "balance", month="2026-03")["monthly"]
    assert dec(dados["expense"]) == Decimal("0")
