from datetime import date
from decimal import Decimal
from math import ceil
from typing import Optional

from fastapi import HTTPException, status as http_status
from sqlalchemy.orm import Session

from app.repositories.account_repository import get_account_by_id
from app.repositories.category_repository import get_category_by_id
from app.repositories.transaction_repository import (
    create_transaction,
    delete_transaction,
    delete_transactions_by_transfer_id,
    get_transaction_by_id,
    get_transactions_by_user,
    update_transaction,
)
from app.schemas.enums import TransactionType


def _valor_com_sinal(type: TransactionType, amount: Decimal) -> Decimal:
    """Regra do sinal: receita positiva, despesa negativa.

    O cliente pode mandar o valor positivo; a despesa é gravada negativa.
    Despesa já negativa continua aceita. Receita negativa é recusada.
    """
    if type == TransactionType.income:
        if amount < 0:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Receitas devem ter valor positivo.",
            )
        return amount
    return -abs(amount)


def _exigir_categoria(db: Session, user_id: int, category_id: int | None,
                      type: TransactionType) -> None:
    """Categoria (se houver) precisa ser do usuário e do mesmo tipo."""
    if category_id is None:
        return

    category = get_category_by_id(db, category_id)

    if not category or category.user_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Categoria não encontrada.",
        )

    if category.type != type.value:
        tipo = "receita" if type == TransactionType.income else "despesa"
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"Escolha uma categoria de {tipo} para esta transação.",
        )


def create_user_transaction(
    db: Session,
    user_id: int,
    account_id: int,
    category_id: int | None,
    type: TransactionType,
    amount: Decimal,
    description: str | None,
    date: date,
    status: str = "pending",
):
    account = get_account_by_id(db, account_id)

    # Conta arquivada não recebe lançamentos novos.
    if not account or account.archived_at is not None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Conta não encontrada.",
        )

    if account.user_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    _exigir_categoria(db, user_id, category_id, type)
    amount = _valor_com_sinal(type, amount)

    transaction = create_transaction(
        db=db,
        user_id=user_id,
        account_id=account_id,
        category_id=category_id,
        type=type.value,
        amount=amount,
        description=description,
        date=date,
        status=status,
    )

    return transaction

def update_user_transaction(
    db: Session,
    user_id: int,
    transaction_id: int,
    account_id: int,
    category_id: Optional[int],
    type: TransactionType,
    amount: Decimal,
    description: Optional[str],
    date: date
):
    transaction = get_transaction_by_id(db, transaction_id)

    if not transaction or transaction.user_id != user_id:
        raise HTTPException(
            status_code=404,
            detail="Transação não encontrada."
        )

    if transaction.transfer_id is not None:
        raise HTTPException(
            status_code=400,
            detail="Esta transação faz parte de uma transferência. "
                   "Edite a transferência (PUT /transfers/{id})."
        )

    account = get_account_by_id(db, account_id)

    # Pode continuar na conta arquivada em que já está, mas não ir para uma.
    movendo_para_arquivada = (
        account is not None
        and account.archived_at is not None
        and account_id != transaction.account_id
    )

    if not account or account.user_id != user_id or movendo_para_arquivada:
        raise HTTPException(
            status_code=404,
            detail="Conta não encontrada."
        )

    _exigir_categoria(db, user_id, category_id, type)
    amount = _valor_com_sinal(type, amount)

    return update_transaction(
        db=db,
        transaction=transaction,
        account_id=account_id,
        category_id=category_id,
        type=type,
        amount=amount,
        description=description,
        date=date
    )

def list_user_transactions(
    db: Session,
    user_id: int,
    page: int,
    limit: int,
    transaction_type: Optional[str] = None,
    category_id: Optional[int] = None,
    account_id: Optional[int] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    result = get_transactions_by_user(
        db=db,
        user_id=user_id,
        page=page,
        limit=limit,
        transaction_type=transaction_type,
        category_id=category_id,
        account_id=account_id,
        status=status,
        start_date=start_date,
        end_date=end_date,
    )

    total = result["total"]
    pages = ceil(total / limit) if total > 0 else 1

    return {
        "page": result["page"],
        "limit": result["limit"],
        "total": total,
        "pages": pages,
        "items": result["items"],
    }


def confirm_user_transaction(
    db: Session,
    user_id: int,
    transaction_id: int,
):
    transaction = get_transaction_by_id(
        db,
        transaction_id,
    )

    if not transaction:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Transação não encontrada.",
        )

    if transaction.user_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    transaction.status = "confirmed"

    db.commit()
    db.refresh(transaction)

    return transaction


def remove_user_transaction(
    db: Session,
    user_id: int,
    transaction_id: int,
):
    transaction = get_transaction_by_id(
        db,
        transaction_id,
    )

    if not transaction:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Transação não encontrada.",
        )

    if transaction.user_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    if transaction.transfer_id is not None:
        # transferência: as duas pontas saem juntas
        delete_transactions_by_transfer_id(
            db,
            user_id,
            transaction.transfer_id,
        )
        return {"message": "Transfer deleted"}

    delete_transaction(
        db,
        transaction_id,
    )

    return {"message": "Transaction deleted"}