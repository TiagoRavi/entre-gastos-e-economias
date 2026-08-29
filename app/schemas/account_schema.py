# app/schemas/account_schema.py

from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal

class AccountCreate(BaseModel):
    name: str
    type: str
    initial_balance: Decimal("0.00")


class AccountResponse(BaseModel):
    id: int
    name: str
    type: str
    initial_balance: Decimal
    balance: Decimal("0.00")
    created_at: datetime

    class Config:
        from_attributes = True