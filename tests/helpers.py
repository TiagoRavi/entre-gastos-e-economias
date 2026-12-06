from dataclasses import dataclass
from decimal import Decimal

from app.core.clock import hoje_local

PASSWORD = "Senha-Teste-123"
API = "/api/v1"


@dataclass
class User:
    id: int
    headers: dict


def register_and_login(client, name: str, email: str) -> User:
    r = client.post(
        f"{API}/auth/register",
        json={"name": name, "email": email, "password": PASSWORD},
    )
    assert r.status_code == 200, r.text
    user_id = r.json()["id"]
    r = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return User(id=user_id, headers={"Authorization": f"Bearer {token}"})


def dec(value) -> Decimal:
    return Decimal(str(value))


_contas_criadas = 0


def make_account(client, user, name=None, type="bank", initial_balance="0.00"):
    # Sem nome: um nome único, porque contas ativas não podem repetir nome.
    global _contas_criadas
    if name is None:
        _contas_criadas += 1
        name = f"Conta {_contas_criadas}"
    r = client.post(
        f"{API}/accounts/",
        headers=user.headers,
        json={"name": name, "type": type, "initial_balance": str(initial_balance)},
    )
    assert r.status_code == 200, r.text
    return r.json()


def make_category(client, user, name="Categoria", type="expense"):
    r = client.post(
        f"{API}/categories/", headers=user.headers, json={"name": name, "type": type}
    )
    assert r.status_code == 200, r.text
    return r.json()


def make_tx(
    client,
    user,
    account_id,
    amount,
    type="expense",
    status="pending",
    day=None,
    category_id=None,
    description="Teste",
):
    r = client.post(
        f"{API}/transactions/",
        headers=user.headers,
        json={
            "account_id": account_id,
            "category_id": category_id,
            "type": type,
            "amount": str(amount),
            "description": description,
            "date": (day or hoje_local()).isoformat(),
            "status": status,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def list_tx(client, user, **params):
    r = client.get(
        f"{API}/transactions/", headers=user.headers, params={"limit": 100, **params}
    )
    assert r.status_code == 200, r.text
    return r.json()["items"]


def list_accounts(client, user):
    r = client.get(f"{API}/accounts/", headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()


def transfer(client, user, from_id, to_id, amount="100.00", day=None, description=None):
    return client.post(
        f"{API}/transfers/",
        headers=user.headers,
        json={
            "from_account_id": from_id,
            "to_account_id": to_id,
            "amount": str(amount),
            "date": (day or hoje_local()).isoformat(),
            "description": description,
        },
    )
