from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.schemas.transfer_schema import TransferCreate, TransferResponse
from app.services.transfer_service import TransferService


router = APIRouter(
    prefix="/transfers",
    tags=["Transfers"]
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=TransferResponse,
    summary="Transfer between accounts"
)
def create_transfer(
    data: TransferCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    try:
        return TransferService.transfer(
            db=db,
            user_id=current_user.id,
            from_account_id=data.from_account_id,
            to_account_id=data.to_account_id,
            amount=data.amount,
            date=data.date,
            description=data.description
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.put(
    "/{transfer_id}",
    response_model=TransferResponse,
    summary="Edit both sides of a transfer"
)
def update_transfer(
    transfer_id: UUID,
    data: TransferCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    try:
        return TransferService.update(
            db=db,
            user_id=current_user.id,
            transfer_id=transfer_id,
            from_account_id=data.from_account_id,
            to_account_id=data.to_account_id,
            amount=data.amount,
            date=data.date,
            description=data.description
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
