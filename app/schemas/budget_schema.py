# app/schemas/budget_schema.py

from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from decimal import Decimal
from typing import Literal


# =========================
# CREATE
# =========================

class BudgetCreate(BaseModel):

    category_id: int
    monthly_limit: Decimal = Field(max_digits=12, decimal_places=2)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)

    @field_validator("monthly_limit")
    @classmethod
    def validate_limit(cls, value: Decimal):

        if value <= 0:
            raise ValueError("O limite mensal deve ser maior que zero")

        return value


# =========================
# RESPONSE (CRUD)
# =========================

class BudgetResponse(BaseModel):

    id: int
    category_id: int
    category_name: str
    monthly_limit: Decimal
    month: int
    year: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }


# =========================
# DASHBOARD / BUDGET STATUS
# =========================

# Situação decidida pelo backend (ver budget_service.budget_status):
# ok = dentro do limite, attention = perto do limite, exceeded = estourou.
BudgetStatus = Literal["ok", "attention", "exceeded"]

# closed = mês já passou; open = mês atual; future = mês que ainda vem.
MonthStatus = Literal["closed", "open", "future"]


class BudgetSummaryItem(BaseModel):

    budget_id: int
    category_id: int
    category_name: str
    monthly_limit: Decimal
    spent: Decimal
    remaining: Decimal
    percentage: Decimal
    status: BudgetStatus
    # Só em mês fechado: sobra do orçamento (negativa se estourou).
    savings: Decimal | None


class BudgetTotals(BaseModel):

    monthly_limit: Decimal
    spent: Decimal
    remaining: Decimal
    # Só em mês fechado: sobras − estouros do mês.
    savings: Decimal | None


class BudgetSummary(BaseModel):

    month: str  # "AAAA-MM"
    month_status: MonthStatus
    items: list[BudgetSummaryItem]
    totals: BudgetTotals