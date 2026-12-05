from datetime import date

import pytest

from tests.helpers import API, dec, make_account, make_tx


@pytest.mark.parametrize(
    "mes", ["2026-13", "2026-00", "2026-1", "abc", "2026/12", "26-12", "2026-12-01"]
)
def test_mes_invalido_devolve_422(client, alice, mes):
    r = client.get(f"{API}/indicators/balance", headers=alice.headers, params={"month": mes})
    assert r.status_code == 422


def test_mes_valido(client, alice):
    r = client.get(f"{API}/indicators/balance", headers=alice.headers, params={"month": "2026-12"})
    assert r.status_code == 200
    assert r.json()["month"] == "2026-12"


@pytest.mark.parametrize(
    "hoje, esperado", [(date(2026, 12, 31), "2026-12"), (date(2027, 1, 1), "2027-01")]
)
def test_mes_padrao_usa_o_dia_local(client, alice, monkeypatch, hoje, esperado):
    monkeypatch.setattr("app.services.indicator_service.hoje_local", lambda: hoje)
    r = client.get(f"{API}/indicators/balance", headers=alice.headers)
    assert r.json()["month"] == esperado


def test_indicador_mensal_separa_os_meses(client, alice):
    acc = make_account(client, alice)["id"]
    make_tx(client, alice, acc, "100.00", type="income", status="confirmed", day=date(2026, 12, 5))
    make_tx(client, alice, acc, "50.00", type="income", status="confirmed", day=date(2026, 11, 30))
    r = client.get(f"{API}/indicators/balance", headers=alice.headers, params={"month": "2026-12"})
    j = r.json()
    assert dec(j["monthly"]["income"]) == 100
    assert dec(j["accumulated"]["income"]) == 150
