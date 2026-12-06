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
    get_accounts_by_user,
    get_account_by_id,
    delete_account,
)


def create_user_account(
    db: Session,
    user_id: int,
    name: str,
    type: str,
    initial_balance: Decimal,
):
    account = create_account(
        db=db,
        user_id=user_id,
        name=name,
        type=type,
        initial_balance=initial_balance,
    )

    return account


def list_user_accounts(
    db: Session,
    user_id: int,
):
    """Lista as contas com o saldo ATUAL.

    Regra R1: saldo = saldo inicial + transações CONFIRMADAS com data até hoje
    (fuso de São Paulo). Pendentes e lançamentos futuros só entram na previsão.
    As despesas já são gravadas negativas, então basta somar os valores.
    """
    accounts = get_accounts_by_user(db, user_id)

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


def remove_user_account(
    db: Session,
    user_id: int,
    account_id: int,
):
    """Conta com transações é ARQUIVADA (histórico e transferências ficam
    intactos); conta sem transações é apagada de verdade."""
    account = get_account_by_id(db, account_id)

    if not account or account.archived_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        )

    if account.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    if account_has_transactions(db, account_id):
        archive_account(db, account)
        return {"message": "Account archived"}

    delete_account(db, account_id)

    return {"message": "Account deleted"}
