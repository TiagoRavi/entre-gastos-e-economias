from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.clock import hoje_local
from app.models.transaction import Transaction
from app.repositories.account_repository import (
    account_has_transactions,
    archive_account,
    create_account,
    find_active_account_by_name,
    get_accounts_by_user,
    get_account_by_id,
    get_archived_accounts_by_user,
    delete_account,
    unarchive_account,
    update_account,
)


def _exigir_nome_livre(db, user_id, name, exclude_id=None):
    # Regra: duas contas ATIVAS do usuário não podem ter o mesmo nome.
    if find_active_account_by_name(db, user_id, name, exclude_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe uma conta ativa com esse nome.",
        )


def _conta_do_usuario(db, user_id, account_id, arquivada: bool):
    """Conta do usuário no estado pedido (ativa ou arquivada); senão 404."""
    account = get_account_by_id(db, account_id)
    if (
        not account
        or account.user_id != user_id
        or (account.archived_at is not None) != arquivada
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conta não encontrada.",
        )
    return account


def create_user_account(
    db: Session,
    user_id: int,
    name: str,
    type: str,
    initial_balance: Decimal,
):
    _exigir_nome_livre(db, user_id, name)

    account = create_account(
        db=db,
        user_id=user_id,
        name=name,
        type=type,
        initial_balance=initial_balance,
    )

    # Conta nova ainda não tem transações: saldo atual = saldo inicial.
    return _com_saldo(db, user_id, [account])[0]


def list_user_accounts(
    db: Session,
    user_id: int,
):
    """Lista as contas com o saldo ATUAL.

    Regra R1: saldo = saldo inicial + transações CONFIRMADAS com data até hoje
    (fuso de São Paulo). Pendentes e lançamentos futuros só entram na previsão.
    As despesas já são gravadas negativas, então basta somar os valores.
    """
    return _com_saldo(db, user_id, get_accounts_by_user(db, user_id))


def _com_saldo(db: Session, user_id: int, accounts: list):
    """Preenche account.balance com o saldo atual (regra R1)."""
    if not accounts:
        return []

    totais = dict(
        db.query(
            Transaction.account_id,
            func.coalesce(func.sum(Transaction.amount), Decimal("0.00")),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.account_id.in_([a.id for a in accounts]),
            Transaction.status == "confirmed",
            Transaction.date <= hoje_local(),
        )
        .group_by(Transaction.account_id)
        .all()
    )

    for account in accounts:
        account.balance = (
            (account.initial_balance or Decimal("0.00"))
            + totais.get(account.id, Decimal("0.00"))
        )

    return accounts


def list_archived_user_accounts(db: Session, user_id: int):
    return _com_saldo(db, user_id, get_archived_accounts_by_user(db, user_id))


def get_user_accounts_summary(db: Session, user_id: int):
    """Contas ativas e o total dos saldos atuais, somado aqui (Decimal)."""
    accounts = list_user_accounts(db, user_id)
    total = sum((a.balance for a in accounts), Decimal("0.00"))
    return {"accounts": accounts, "total_balance": total}


def update_user_account(db: Session, user_id: int, account_id: int, name: str, type: str):
    """Muda só nome e tipo; o saldo inicial fica como está."""
    account = _conta_do_usuario(db, user_id, account_id, arquivada=False)
    _exigir_nome_livre(db, user_id, name, exclude_id=account.id)
    update_account(db, account, name, type)
    return _com_saldo(db, user_id, [account])[0]


def unarchive_user_account(db: Session, user_id: int, account_id: int):
    account = _conta_do_usuario(db, user_id, account_id, arquivada=True)
    _exigir_nome_livre(db, user_id, account.name, exclude_id=account.id)
    unarchive_account(db, account)
    return _com_saldo(db, user_id, [account])[0]


def remove_user_account(
    db: Session,
    user_id: int,
    account_id: int,
):
    """Conta com transações é ARQUIVADA (histórico e transferências ficam
    intactos); conta sem transações é apagada de verdade."""
    account = _conta_do_usuario(db, user_id, account_id, arquivada=False)

    if account_has_transactions(db, account_id):
        archive_account(db, account)
        return {"message": "Account archived", "result": "archived"}

    delete_account(db, account_id)

    return {"message": "Account deleted", "result": "deleted"}
