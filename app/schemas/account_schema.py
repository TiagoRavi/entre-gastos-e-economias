# app/schemas/account_schema.py

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

# Mesmo conjunto de app/constants/account_types.py
AccountType = Literal["bank", "cash", "credit_card", "savings"]
NAME_MAX_LENGTH = 100


def _validar_nome(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Informe o nome da conta.")
    if len(value) > NAME_MAX_LENGTH:
        raise ValueError(f"O nome pode ter no máximo {NAME_MAX_LENGTH} caracteres.")
    return value


class AccountCreate(BaseModel):
    name: str
    type: AccountType
    # Pode ser negativo (ex.: cartão que já começa devendo).
    initial_balance: Decimal = Field(Decimal("0.00"), max_digits=12, decimal_places=2)

    _nome = field_validator("name")(_validar_nome)


class AccountUpdate(BaseModel):
    # Saldo inicial não muda: alteraria o saldo de todo o histórico.
    name: str
    type: AccountType

    _nome = field_validator("name")(_validar_nome)


class AccountResponse(BaseModel):
    id: int
    name: str
    type: str
    initial_balance: Decimal
    balance: Decimal = Decimal("0.00")
    created_at: datetime
    archived_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AccountSummary(BaseModel):
    accounts: list[AccountResponse]
    total_balance: Decimal  # soma dos saldos atuais das contas ativas
