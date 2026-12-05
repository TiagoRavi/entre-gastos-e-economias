from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from app.schemas.transaction_schema import TransactionResponse


class TransferCreate(BaseModel):
    from_account_id: int
    to_account_id: int
    amount: Decimal
    description: Optional[str] = None
    date: date


class TransferResponse(BaseModel):
    transfer_id: UUID
    from_transaction: TransactionResponse
    to_transaction: TransactionResponse
