"""Filtros da listagem de transações (GET /transactions/)."""
from datetime import date

from tests.helpers import API, list_tx, make_account, make_tx

D1, D2, D3 = date(2026, 3, 10), date(2026, 3, 20), date(2026, 3, 31)


def _cenario(client, user):
    acc = make_account(client, user)["id"]
    for dia, valor in ((D1, "-10.00"), (D2, "-20.00"), (D3, "-30.00")):
        make_tx(client, user, acc, valor, status="confirmed", day=dia)
    make_tx(client, user, acc, "100.00", type="income", status="confirmed", day=D2)


def _datas(itens):
    return sorted(t["date"] for t in itens)


def test_periodo_inclui_as_duas_pontas(client, alice):
    _cenario(client, alice)
    itens = list_tx(client, alice, start_date=D1.isoformat(), end_date=D2.isoformat())
    assert _datas(itens) == [D1.isoformat(), D2.isoformat(), D2.isoformat()]


def test_so_data_inicial_ou_so_final(client, alice):
    _cenario(client, alice)
    assert _datas(list_tx(client, alice, start_date=D3.isoformat())) == [D3.isoformat()]
    assert _datas(list_tx(client, alice, end_date=D1.isoformat())) == [D1.isoformat()]


def test_periodo_combina_com_tipo(client, alice):
    _cenario(client, alice)
    itens = list_tx(client, alice, start_date=D2.isoformat(), end_date=D2.isoformat(),
                    transaction_type="income")
    assert [(t["date"], t["type"]) for t in itens] == [(D2.isoformat(), "income")]


def test_periodo_invertido_volta_vazio(client, alice):
    _cenario(client, alice)
    assert list_tx(client, alice, start_date=D3.isoformat(), end_date=D1.isoformat()) == []


def test_data_invalida_e_recusada(client, alice):
    r = client.get(f"{API}/transactions/", headers=alice.headers,
                   params={"start_date": "31/03/2026"})
    assert r.status_code == 422


def test_periodo_nao_mostra_transacoes_de_outro_usuario(client, alice, bob):
    _cenario(client, bob)
    assert list_tx(client, alice, start_date=D1.isoformat(), end_date=D3.isoformat()) == []
