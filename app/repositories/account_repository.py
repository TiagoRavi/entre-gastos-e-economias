from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.transaction import Transaction


def create_account(
    db: Session,
    user_id: int,
    name: str,
    type: str,
    initial_balance: Decimal = Decimal("0.00"),
) -> Account:
    account = Account(
        user_id=user_id,
        name=name,
        type=type,
        initial_balance=initial_balance,
    )

    db.add(account)
    db.commit()
    db.refresh(account)

    return account


def get_accounts_by_user(
    db: Session,
    user_id: int,
):
    # Só contas ativas: as arquivadas não aparecem nas listas.
    return (
        db.query(Account)
        .filter(
            Account.user_id == user_id,
            Account.archived_at.is_(None),
        )
        .all()
    )


def get_account_by_id(
    db: Session,
    account_id: int,
):
    return (
        db.query(Account)
        .filter(Account.id == account_id)
        .first()
    )


def delete_account(
    db: Session,
    account_id: int,
):
    account = (
        db.query(Account)
        .filter(Account.id == account_id)
        .first()
    )

    if not account:
        return None

    db.delete(account)
    db.commit()

    return account

def account_has_transactions(
    db: Session,
    account_id: int,
) -> bool:
    return (
        db.query(Transaction.id)
        .filter(Transaction.account_id == account_id)
        .first()
        is not None
    )


def archive_account(
    db: Session,
    account: Account,
) -> Account:
    account.archived_at = func.now()

    db.commit()
    db.refresh(account)

    return account
