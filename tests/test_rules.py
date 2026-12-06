"""Regras de negócio decididas (R1-R3 e correlatas).

Testes sem marca = comportamento que já deve funcionar.
Testes com xfail(strict) = regra decidida que o sistema AINDA NÃO cumpre:
quando a correção for feita o teste passa e a suíte avisa para tirar a marca.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.core.clock import hoje_local
from app.core.database import engine
from tests.helpers import (
    API, dec, list_accounts, list_tx, make_account, make_category, make_tx, transfer,
)

HOJE = hoje_local()  # dia em São Paulo, igual ao app (o container roda em UTC)


def _saldo(client, user, account_id):
    acc = next(a for a in list_accounts(client, user) if a["id"] == account_id)
    return dec(acc["balance"])


# ---------- validações de sinal (já existem) ----------

def test_receita_deve_ser_positiva_e_despesa_negativa(client, alice):
    acc = make_account(client, alice)["id"]
    base = {"account_id": acc, "date": HOJE.isoformat()}
    r = client.post(f"{API}/transactions/", headers=alice.headers,
                    json={**base, "type": "income", "amount": "-10.00"})
    assert r.status_code == 400
    r = client.post(f"{API}/transactions/", headers=alice.headers,
                    json={**base, "type": "expense", "amount": "10.00"})
    assert r.status_code == 400
    r = client.post(f"{API}/transactions/", headers=alice.headers,
                    json={**base, "type": "expense", "amount": "0"})
    assert r.status_code == 422


# ---------- R1: pendente só afeta previsão ----------

def test_r1_saldo_da_conta_ignora_pendentes(client, alice):
    acc = make_account(client, alice, initial_balance="100.00")["id"]
    make_tx(client, alice, acc, "50.00", type="income", status="confirmed")
    make_tx(client, alice, acc, "-30.00", type="expense", status="pending")
    assert _saldo(client, alice, acc) == Decimal("150.00")


def test_saldo_atual_ignora_confirmada_futura(client, alice):
    acc = make_account(client, alice, initial_balance="100.00")["id"]
    make_tx(client, alice, acc, "-40.00", status="confirmed", day=HOJE + timedelta(days=10))
    assert _saldo(client, alice, acc) == Decimal("100.00")


def test_r1_indicadores_contam_so_confirmadas(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "200.00", type="income", status="confirmed")
    make_tx(client, alice, acc, "999.00", type="income", status="pending")
    make_tx(client, alice, acc, "-50.00", type="expense", status="confirmed")
    make_tx(client, alice, acc, "-77.00", type="expense", status="pending")
    r = client.get(f"{API}/indicators/balance", headers=alice.headers)
    m = r.json()["monthly"]
    assert dec(m["income"]) == Decimal("200.00")
    assert dec(m["expense"]) == Decimal("50.00")


# ---------- R2: transferência ----------

def test_r2_transferencia_gera_duas_pontas(client, alice):
    a = make_account(client, alice, "A", initial_balance="500.00")["id"]
    b = make_account(client, alice, "B")["id"]
    r = transfer(client, alice, a, b, "100.00", description="Pix para poupança")
    assert r.status_code == 201, r.text
    saida = [t for t in list_tx(client, alice, account_id=a)]
    entrada = [t for t in list_tx(client, alice, account_id=b)]
    assert len(saida) == 1 and len(entrada) == 1
    assert dec(saida[0]["amount"]) == Decimal("-100.00")
    assert dec(entrada[0]["amount"]) == Decimal("100.00")
    assert saida[0]["date"] == entrada[0]["date"]


def test_r2_transferencia_invalida(client, alice):
    a = make_account(client, alice)["id"]
    b = make_account(client, alice)["id"]
    assert transfer(client, alice, a, a).status_code == 400
    assert transfer(client, alice, a, b, "0").status_code == 400
    assert transfer(client, alice, a, b, "-5").status_code == 400
    assert list_tx(client, alice) == []


def test_r2_transferencia_nasce_confirmada(client, alice):
    a = make_account(client, alice, initial_balance="500.00")["id"]
    b = make_account(client, alice)["id"]
    transfer(client, alice, a, b, "100.00")
    assert {t["status"] for t in list_tx(client, alice)} == {"confirmed"}


def test_r2_transferencia_nao_vira_receita_nem_despesa(client, alice):
    a = make_account(client, alice, initial_balance="500.00")["id"]
    b = make_account(client, alice)["id"]
    transfer(client, alice, a, b, "100.00", description="Pix para poupança")
    for t in list_tx(client, alice):
        client.patch(f"{API}/transactions/{t['id']}/confirm", headers=alice.headers)
    m = client.get(f"{API}/indicators/balance", headers=alice.headers).json()["monthly"]
    assert dec(m["income"]) == Decimal("0.00")
    assert dec(m["expense"]) == Decimal("0.00")


def test_r2_excluir_uma_ponta_exclui_o_par(client, alice):
    a = make_account(client, alice, initial_balance="500.00")["id"]
    b = make_account(client, alice)["id"]
    transfer(client, alice, a, b, "100.00")
    ponta = list_tx(client, alice, account_id=a)[0]
    assert client.delete(f"{API}/transactions/{ponta['id']}", headers=alice.headers).status_code == 200
    assert list_tx(client, alice) == []


# ---------- contas: arquivar em vez de apagar ----------

@pytest.mark.xfail(reason="Conta com transações deve ser arquivada, não apagar histórico")
def test_excluir_conta_com_transacoes_preserva_historico(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "-10.00", status="confirmed")
    client.delete(f"{API}/accounts/{acc}", headers=alice.headers)
    assert [a["id"] for a in list_accounts(client, alice)] == []
    assert len(list_tx(client, alice)) == 1


@pytest.mark.xfail(reason="Excluir conta não pode deixar a outra ponta de uma transferência sozinha")
def test_excluir_conta_nao_deixa_transferencia_pela_metade(client, alice):
    # Vale para qualquer solução (recusar ou arquivar): todo transfer_id
    # que sobrar no banco precisa continuar com as duas pontas.
    a = make_account(client, alice, "A", initial_balance="500.00")["id"]
    b = make_account(client, alice, "B")["id"]
    assert transfer(client, alice, a, b, "100.00").status_code == 201
    client.delete(f"{API}/accounts/{a}", headers=alice.headers)
    with engine.connect() as conn:
        incompletas = conn.execute(text(
            "SELECT transfer_id FROM transactions WHERE transfer_id IS NOT NULL "
            "GROUP BY transfer_id HAVING count(*) <> 2"
        )).all()
    assert incompletas == []


# ---------- categorias: excluir não pode apagar transações ----------

def test_excluir_categoria_deixa_transacoes_sem_categoria(client, alice):
    # Regra decidida: a categoria sai, as transações ficam "Sem categoria"
    # e os orçamentos da categoria são apagados.
    acc = make_account(client, alice, initial_balance="100.00")["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    make_tx(client, alice, acc, "-30.00", status="confirmed", category_id=cat)
    r = client.post(f"{API}/budgets/", headers=alice.headers,
                    json={"category_id": cat, "monthly_limit": "200.00",
                          "month": HOJE.month, "year": HOJE.year})
    assert r.status_code == 201, r.text

    r = client.delete(f"{API}/categories/{cat}", headers=alice.headers)
    assert r.status_code == 200, r.text

    tx = list_tx(client, alice)
    assert len(tx) == 1 and tx[0]["category_id"] is None
    assert _saldo(client, alice, acc) == Decimal("70.00")
    assert client.get(f"{API}/categories/", headers=alice.headers).json() == []
    assert client.get(f"{API}/budgets/", headers=alice.headers).json() == []


# ---------- orçamento: gasto só de confirmadas ----------

def test_orcamento_gasto_so_confirmadas(client, alice):
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    make_tx(client, alice, acc, "-30.00", status="confirmed", category_id=cat)
    make_tx(client, alice, acc, "-50.00", status="pending", category_id=cat)
    r = client.post(f"{API}/budgets/", headers=alice.headers,
                    json={"category_id": cat, "monthly_limit": "200.00",
                          "month": HOJE.month, "year": HOJE.year})
    assert r.status_code == 201, r.text
    resumo = client.get(f"{API}/budgets/summary", headers=alice.headers).json()
    assert abs(dec(resumo[0]["spent"])) == Decimal("30.00")


# ---------- R1: saldo atual (casos que já devem valer) ----------

def test_saldo_soma_confirmadas_ate_hoje(client, alice):
    acc = make_account(client, alice, initial_balance="100.00")["id"]
    make_tx(client, alice, acc, "300.00", type="income", status="confirmed")
    make_tx(client, alice, acc, "-120.50", type="expense", status="confirmed")
    make_tx(client, alice, acc, "-1000.00", type="expense", status="pending")
    assert _saldo(client, alice, acc) == Decimal("279.50")


def test_saldo_de_cada_conta_e_independente(client, alice):
    a = make_account(client, alice, "A", initial_balance="10.00")["id"]
    b = make_account(client, alice, "B", initial_balance="20.00")["id"]
    make_tx(client, alice, a, "5.00", type="income", status="confirmed")
    make_tx(client, alice, b, "-8.00", type="expense", status="confirmed")
    assert _saldo(client, alice, a) == Decimal("15.00")
    assert _saldo(client, alice, b) == Decimal("12.00")


def test_listar_contas_sem_contas(client, alice):
    assert list_accounts(client, alice) == []


# ---------- taxa de poupança: (receita - despesa) / receita ----------

def _taxa_poupanca(client, user):
    r = client.get(f"{API}/indicators/savings-rate", headers=user.headers)
    assert r.status_code == 200, r.text
    return dec(r.json()["monthly"]["savings_rate"])


def test_taxa_de_poupanca_desconta_as_despesas(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "1000.00", type="income", status="confirmed")
    make_tx(client, alice, acc, "-300.00", type="expense", status="confirmed")
    assert _taxa_poupanca(client, alice) == Decimal("0.7")


def test_taxa_de_poupanca_ignora_pendentes(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "1000.00", type="income", status="confirmed")
    make_tx(client, alice, acc, "-300.00", type="expense", status="confirmed")
    make_tx(client, alice, acc, "5000.00", type="income", status="pending")
    make_tx(client, alice, acc, "-500.00", type="expense", status="pending")
    assert _taxa_poupanca(client, alice) == Decimal("0.7")
