from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime
from typing import Literal, Optional, List
from decimal import Decimal
from uuid import UUID

from app.schemas.enums import TransactionType


# Valor: pode vir positivo; o sinal é aplicado pelo backend conforme o tipo
# (despesa é gravada negativa). Até 10 dígitos inteiros e 2 decimais.
Amount = Decimal
AMOUNT_FIELD = dict(max_digits=12, decimal_places=2)


class TransactionCreate(BaseModel):
    account_id: int
    category_id: Optional[int] = None
    type: TransactionType
    amount: Amount = Field(**AMOUNT_FIELD)
    description: Optional[str] = Field(None, max_length=255)
    date: date
    status: Literal["pending", "confirmed"] = "pending"

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value):
        if value == 0:
            raise ValueError("O valor não pode ser zero.")
        return value

class TransactionUpdate(BaseModel):
    account_id: int
    category_id: Optional[int] = None
    type: TransactionType
    amount: Amount = Field(**AMOUNT_FIELD)
    description: Optional[str] = Field(None, max_length=255)
    date: date

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value):
        if value == 0:
            raise ValueError("O valor não pode ser zero.")
        return value

class TransactionResponse(BaseModel):
    id: int
    account_id: int
    category_id: Optional[int]
    type: TransactionType
    amount: Decimal
    description: Optional[str]
    date: date
    status: str
    transfer_id: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    items: List[TransactionResponse]
    page: int
    limit: int
    total: int  # quantas transações batem com os filtros
    pages: int