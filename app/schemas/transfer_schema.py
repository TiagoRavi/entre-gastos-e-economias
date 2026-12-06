from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.transaction_schema import TransactionResponse


class TransferCreate(BaseModel):
    from_account_id: int
    to_account_id: int
    amount: Decimal = Field(max_digits=12, decimal_places=2)
    description: Optional[str] = Field(None, max_length=255)
    date: date


class TransferResponse(BaseModel):
    transfer_id: UUID
    from_transaction: TransactionResponse
    to_transaction: TransactionResponse
