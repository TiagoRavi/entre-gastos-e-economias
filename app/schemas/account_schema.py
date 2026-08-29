# app/schemas/account_schema.py

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class AccountCreate(BaseModel):
    name: str
    type: str
    initial_balance: Decimal = Decimal("0.00")


class AccountResponse(BaseModel):
    id: int
    name: str
    type: str
    initial_balance: Decimal
    balance: Decimal = Decimal("0.00")
    created_at: datetime

    class Config:
        from_attributes = True