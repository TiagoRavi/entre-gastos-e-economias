"""Categorias: criar com validação, renomear e nomes únicos por tipo."""
from datetime import date

from tests.helpers import API, make_account, make_category, make_tx


def _criar(client, user, name, type="expense"):
    return client.post(f"{API}/categories/", headers=user.headers,
                       json={"name": name, "type": type})


def _renomear(client, user, cat_id, name):
    return client.put(f"{API}/categories/{cat_id}", headers=user.headers,
                      json={"name": name})


def _nomes(client, user):
    return [c["name"] for c in client.get(f"{API}/categories/", headers=user.headers).json()]


def test_renomear_troca_so_o_nome(client, alice):
    cat = make_category(client, alice, "Mercdo")
    r = _renomear(client, alice, cat["id"], "  Mercado  ")
    assert r.status_code == 200, r.text
    novo = r.json()
    assert (novo["id"], novo["name"], novo["type"]) == (cat["id"], "Mercado", "expense")
    assert _nomes(client, alice) == ["Mercado"]


def test_renomear_nao_mexe_em_transacoes_e_orcamentos(client, alice):
    acc = make_account(client, alice)["id"]
    cat = make_category(client, alice, "Aluguell")["id"]
    make_tx(client, alice, acc, "-900.00", status="confirmed", category_id=cat,
            day=date(2026, 3, 5))
    r = client.post(f"{API}/budgets/", headers=alice.headers,
                    json={"category_id": cat, "monthly_limit": "1000.00",
                          "month": 3, "year": 2026})
    assert r.status_code == 201, r.text

    assert _renomear(client, alice, cat, "Aluguel").status_code == 200

    tx = client.get(f"{API}/transactions/", headers=alice.headers).json()["items"]
    assert [t["category_id"] for t in tx] == [cat]
    resumo = client.get(f"{API}/budgets/summary", headers=alice.headers,
                        params={"month": "2026-03"}).json()
    assert [(i["category_name"], i["spent"]) for i in resumo["items"]] == [("Aluguel", "900.00")]


def test_nome_repetido_no_mesmo_tipo_e_recusado(client, alice):
    make_category(client, alice, "Mercado")
    r = _criar(client, alice, " mercado ")
    assert r.status_code == 400
    assert r.json()["detail"] == "Já existe uma categoria de despesa com esse nome."


def test_mesmo_nome_em_tipos_diferentes_pode(client, alice):
    make_category(client, alice, "Investimentos", type="expense")
    assert _criar(client, alice, "Investimentos", type="income").status_code == 200


def test_renomear_para_nome_de_outra_categoria_e_recusado(client, alice):
    make_category(client, alice, "Mercado")
    outra = make_category(client, alice, "Feira")["id"]
    r = _renomear(client, alice, outra, "MERCADO")
    assert r.status_code == 400
    assert sorted(_nomes(client, alice)) == ["Feira", "Mercado"]


def test_renomear_mudando_so_maiusculas_pode(client, alice):
    cat = make_category(client, alice, "mercado")["id"]
    r = _renomear(client, alice, cat, "Mercado")
    assert r.status_code == 200, r.text
    assert _nomes(client, alice) == ["Mercado"]


def test_nome_de_outro_usuario_nao_conta(client, alice, bob):
    make_category(client, bob, "Mercado")
    assert _criar(client, alice, "Mercado").status_code == 200


def test_nome_vazio_ou_longo_e_tipo_invalido(client, alice):
    assert _criar(client, alice, "   ").status_code == 422
    assert _criar(client, alice, "x" * 101).status_code == 422
    assert _criar(client, alice, "x" * 100).status_code == 200
    assert _criar(client, alice, "Outra", type="xyz").status_code == 422
    cat = make_category(client, alice, "Mercado")["id"]
    assert _renomear(client, alice, cat, "").status_code == 422
    assert _renomear(client, alice, cat, "y" * 101).status_code == 422


def test_renomear_categoria_inexistente(client, alice):
    r = _renomear(client, alice, 999999, "Nada")
    assert r.status_code == 404


def test_nao_renomeia_categoria_alheia(client, alice, bob):
    cat = make_category(client, alice, "Mercado")["id"]
    r = _renomear(client, bob, cat, "Hackeado")
    assert r.status_code in (403, 404)
    assert _nomes(client, alice) == ["Mercado"]


def test_lista_vem_ordenada_por_nome(client, alice):
    for nome in ("transporte", "Aluguel", "mercado"):
        make_category(client, alice, nome)
    assert _nomes(client, alice) == ["Aluguel", "mercado", "transporte"]
