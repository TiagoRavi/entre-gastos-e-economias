"""Orçamentos por mês: listagem, resumo (gasto, totais, situação) e criação."""
from datetime import date
from decimal import Decimal

from app.core.clock import hoje_local
from tests.helpers import API, dec, make_account, make_category, make_tx

MAR, ABR = date(2026, 3, 15), date(2026, 4, 10)


def _criar(client, user, cat, limite, mes=3, ano=2026):
    return client.post(f"{API}/budgets/", headers=user.headers,
                       json={"category_id": cat, "monthly_limit": limite,
                             "month": mes, "year": ano})


def _resumo(client, user, month="2026-03"):
    r = client.get(f"{API}/budgets/summary", headers=user.headers,
                   params={"month": month} if month else None)
    assert r.status_code == 200, r.text
    return r.json()


def test_listagem_filtra_pelo_mes(client, alice):
    cat = make_category(client, alice, "Mercado")["id"]
    assert _criar(client, alice, cat, "100.00", mes=3).status_code == 201
    assert _criar(client, alice, cat, "200.00", mes=4).status_code == 201

    r = client.get(f"{API}/budgets/", headers=alice.headers, params={"month": "2026-04"})
    assert r.status_code == 200, r.text
    itens = r.json()
    assert [(b["month"], b["year"], dec(b["monthly_limit"])) for b in itens] == [
        (4, 2026, Decimal("200.00"))
    ]


def test_sem_mes_usa_o_mes_atual(client, alice):
    hoje = hoje_local()
    cat = make_category(client, alice, "Mercado")["id"]
    assert _criar(client, alice, cat, "100.00", mes=hoje.month, ano=hoje.year).status_code == 201
    assert _criar(client, alice, cat, "999.00", mes=hoje.month % 12 + 1,
                  ano=hoje.year + (hoje.month == 12)).status_code == 201

    assert len(client.get(f"{API}/budgets/", headers=alice.headers).json()) == 1
    resumo = _resumo(client, alice, month=None)
    assert resumo["month"] == f"{hoje.year}-{hoje.month:02d}"
    assert [dec(i["monthly_limit"]) for i in resumo["items"]] == [Decimal("100.00")]


def test_resumo_conta_so_despesas_confirmadas_do_mes(client, alice):
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    make_tx(client, alice, acc, "-30.00", status="confirmed", category_id=cat, day=MAR)
    make_tx(client, alice, acc, "-50.00", status="pending", category_id=cat, day=MAR)
    make_tx(client, alice, acc, "-70.00", status="confirmed", category_id=cat, day=ABR)
    assert _criar(client, alice, cat, "200.00").status_code == 201

    item = _resumo(client, alice)["items"][0]
    assert dec(item["spent"]) == Decimal("30.00")
    assert dec(item["remaining"]) == Decimal("170.00")
    assert dec(item["percentage"]) == Decimal("15.00")
    assert isinstance(item["budget_id"], int)


def test_valores_saem_como_decimal_e_nao_float(client, alice):
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Mercado")["id"]
    make_tx(client, alice, acc, "-10.00", status="confirmed", category_id=cat, day=MAR)
    assert _criar(client, alice, cat, "30.00").status_code == 201

    item = _resumo(client, alice)["items"][0]
    for campo in ("monthly_limit", "spent", "remaining", "percentage"):
        assert isinstance(item[campo], str), campo
    assert item["percentage"] == "33.33"


def test_situacao_e_decidida_pelo_backend(client, alice):
    acc = make_account(client, alice)["id"]
    casos = {"Ok": "-69.99", "Atencao": "-70.00", "NoLimite": "-100.00", "Estourou": "-100.01"}
    for nome, gasto in casos.items():
        cat = make_category(client, alice, nome)["id"]
        make_tx(client, alice, acc, gasto, status="confirmed", category_id=cat, day=MAR)
        assert _criar(client, alice, cat, "100.00").status_code == 201

    situacao = {i["category_name"]: i["status"] for i in _resumo(client, alice)["items"]}
    assert situacao == {"Ok": "ok", "Atencao": "attention",
                        "NoLimite": "attention", "Estourou": "exceeded"}


def test_totais_do_mes(client, alice):
    acc = make_account(client, alice)["id"]
    a = make_category(client, alice, "A")["id"]
    b = make_category(client, alice, "B")["id"]
    make_tx(client, alice, acc, "-40.00", status="confirmed", category_id=a, day=MAR)
    make_tx(client, alice, acc, "-250.00", status="confirmed", category_id=b, day=MAR)
    assert _criar(client, alice, a, "100.00").status_code == 201
    assert _criar(client, alice, b, "200.00").status_code == 201
    assert _criar(client, alice, a, "5000.00", mes=4).status_code == 201  # outro mês

    totais = _resumo(client, alice)["totals"]
    assert {k: dec(v) for k, v in totais.items()} == {
        "monthly_limit": Decimal("300.00"),
        "spent": Decimal("290.00"),
        "remaining": Decimal("10.00"),
        "savings": Decimal("10.00"),  # março/2026 já fechou
    }


def test_mes_sem_orcamentos(client, alice):
    resumo = _resumo(client, alice)
    assert resumo["items"] == []
    assert dec(resumo["totals"]["spent"]) == Decimal("0")


def test_nao_cria_orcamento_para_categoria_de_receita(client, alice):
    cat = make_category(client, alice, "Salário", type="income")["id"]
    r = _criar(client, alice, cat, "100.00")
    assert r.status_code == 400
    assert "despesa" in r.json()["detail"]


def test_orcamento_repetido_no_mesmo_mes(client, alice):
    cat = make_category(client, alice, "Mercado")["id"]
    assert _criar(client, alice, cat, "100.00").status_code == 201
    r = _criar(client, alice, cat, "150.00")
    assert r.status_code == 400
    assert r.json()["detail"] == "Já existe um orçamento para essa categoria nesse mês."


def test_mes_invalido(client, alice):
    cat = make_category(client, alice, "Mercado")["id"]
    assert _criar(client, alice, cat, "100.00", mes=13).status_code == 422
    for path in ("/budgets/", "/budgets/summary"):
        r = client.get(f"{API}{path}", headers=alice.headers, params={"month": "03/2026"})
        assert r.status_code == 422, path


def test_resumo_nao_mistura_usuarios(client, alice, bob):
    acc = make_account(client, bob)["id"]
    cat = make_category(client, bob, "Mercado")["id"]
    make_tx(client, bob, acc, "-30.00", status="confirmed", category_id=cat, day=MAR)
    assert _criar(client, bob, cat, "100.00").status_code == 201
    assert _resumo(client, alice)["items"] == []


# ---------- economia: sobra do orçamento quando o mês fecha ----------

def _mes(delta):
    """(ano, mês) relativo ao mês atual em São Paulo."""
    hoje = hoje_local()
    total = hoje.year * 12 + hoje.month - 1 + delta
    return total // 12, total % 12 + 1


def _dia(delta):
    ano, mes = _mes(delta)
    return date(ano, mes, 1)


def test_mes_fechado_sobra_vira_economia_liquida(client, alice):
    ano, mes = _mes(-1)
    acc = make_account(client, alice)["id"]
    aluguel = make_category(client, alice, "Aluguel")["id"]
    mercado = make_category(client, alice, "Mercado")["id"]
    make_tx(client, alice, acc, "-900.00", status="confirmed", category_id=aluguel, day=_dia(-1))
    make_tx(client, alice, acc, "-620.00", status="confirmed", category_id=mercado, day=_dia(-1))
    assert _criar(client, alice, aluguel, "1000.00", mes=mes, ano=ano).status_code == 201
    assert _criar(client, alice, mercado, "500.00", mes=mes, ano=ano).status_code == 201

    resumo = _resumo(client, alice, month=f"{ano}-{mes:02d}")
    assert resumo["month_status"] == "closed"
    economia = {i["category_name"]: dec(i["savings"]) for i in resumo["items"]}
    assert economia == {"Aluguel": Decimal("100.00"), "Mercado": Decimal("-120.00")}
    # saldo líquido: sobras − estouros
    assert dec(resumo["totals"]["savings"]) == Decimal("-20.00")


def test_mes_atual_ainda_nao_tem_economia(client, alice):
    ano, mes = _mes(0)
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Aluguel")["id"]
    make_tx(client, alice, acc, "-900.00", status="confirmed", category_id=cat, day=_dia(0))
    assert _criar(client, alice, cat, "1000.00", mes=mes, ano=ano).status_code == 201

    resumo = _resumo(client, alice, month=None)
    assert resumo["month_status"] == "open"
    assert resumo["items"][0]["savings"] is None
    assert dec(resumo["items"][0]["remaining"]) == Decimal("100.00")
    assert resumo["totals"]["savings"] is None


def test_mes_futuro_nao_tem_economia(client, alice):
    ano, mes = _mes(1)
    cat = make_category(client, alice, "Aluguel")["id"]
    assert _criar(client, alice, cat, "1000.00", mes=mes, ano=ano).status_code == 201

    resumo = _resumo(client, alice, month=f"{ano}-{mes:02d}")
    assert resumo["month_status"] == "future"
    assert resumo["items"][0]["savings"] is None
    assert resumo["totals"]["savings"] is None


def test_virada_do_mes_usa_o_dia_em_sao_paulo(monkeypatch):
    # 01/01 às 01:00 UTC ainda é 31/12 em São Paulo: dezembro segue aberto.
    from datetime import datetime, timezone

    from app.core import clock
    from app.services import budget_service

    agora = datetime(2027, 1, 1, 1, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(budget_service, "hoje_local", lambda: clock.hoje_local(agora))
    assert budget_service.month_status(2026, 12) == "open"
    assert budget_service.month_status(2026, 11) == "closed"
    assert budget_service.month_status(2027, 1) == "future"
