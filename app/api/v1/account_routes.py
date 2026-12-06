# app/api/v1/account_routes.py

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.schemas.account_schema import (
    AccountCreate,
    AccountResponse,
    AccountSummary,
    AccountUpdate,
)
from app.services.account_service import (
    create_user_account,
    get_user_accounts_summary,
    list_archived_user_accounts,
    list_user_accounts,
    remove_user_account,
    unarchive_user_account,
    update_user_account,
)


router = APIRouter(
    prefix="/accounts",
    tags=["Accounts"]
)


@router.post("/", response_model=AccountResponse)
def create_account(
    account_data: AccountCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    return create_user_account(
        db=db,
        user_id=current_user.id,
        name=account_data.name,
        type=account_data.type,
        initial_balance=account_data.initial_balance
    )


@router.get("/", response_model=list[AccountResponse])
def list_accounts(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    return list_user_accounts(
        db,
        current_user.id
    )


@router.get("/summary", response_model=AccountSummary)
def accounts_summary(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Contas ativas com saldo atual e o total (calculado aqui)."""
    return get_user_accounts_summary(db, current_user.id)


@router.get("/archived", response_model=list[AccountResponse])
def list_archived_accounts(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return list_archived_user_accounts(db, current_user.id)


@router.put("/{account_id}", response_model=AccountResponse)
def update_account(
    account_id: int,
    account_data: AccountUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return update_user_account(
        db, current_user.id, account_id, account_data.name, account_data.type
    )


@router.post("/{account_id}/unarchive", response_model=AccountResponse)
def unarchive_account(
    account_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return unarchive_user_account(db, current_user.id, account_id)


@router.delete("/{account_id}")
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    return remove_user_account(
        db,
        current_user.id,
        account_id
    )