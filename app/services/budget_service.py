from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.budget_repository import (
    create_budget,
    get_budgets_by_user,
    get_budget_by_category,
    delete_budget,
    get_budget_by_id,
    get_budget_spending,
)
from app.repositories.category_repository import get_category_by_id
from app.core.clock import hoje_local
from app.services.indicator_service import _resolve_month

# A partir de quantos % do limite o orçamento entra em "atenção".
ATTENTION_FROM_PERCENT = Decimal("70")
CENTS = Decimal("0.01")


def budget_status(spent: Decimal, monthly_limit: Decimal, percentage: Decimal) -> str:
    if spent > monthly_limit:
        return "exceeded"
    if percentage >= ATTENTION_FROM_PERCENT:
        return "attention"
    return "ok"


def month_status(year: int, month: int) -> str:
    """Mês em relação a hoje (São Paulo): closed, open ou future."""
    hoje = hoje_local()
    if (year, month) < (hoje.year, hoje.month):
        return "closed"
    if (year, month) == (hoje.year, hoje.month):
        return "open"
    return "future"


def _to_response(budget, category_name: str) -> dict:
    return {
        "id": budget.id,
        "category_id": budget.category_id,
        "category_name": category_name,
        "monthly_limit": budget.monthly_limit,
        "month": budget.month,
        "year": budget.year,
        "created_at": budget.created_at,
    }


def create_user_budget(
    db: Session,
    user_id: int,
    category_id: int,
    monthly_limit: Decimal,
    month: int,
    year: int,
):
    category = get_category_by_id(db, category_id)

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoria não encontrada.",
        )

    if category.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    # Orçamento é limite de gasto: só faz sentido em categoria de despesa.
    if category.type != "expense":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Orçamento só pode ser criado para categoria de despesa.",
        )

    # Evita orçamento duplicado por categoria + mês + ano
    existing_budget = get_budget_by_category(
        db,
        user_id,
        category_id,
        month,
        year,
    )

    if existing_budget:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um orçamento para essa categoria nesse mês.",
        )

    budget = create_budget(
        db=db,
        user_id=user_id,
        category_id=category_id,
        monthly_limit=monthly_limit,
        month=month,
        year=year,
    )

    return _to_response(budget, category.name)


def list_user_budgets(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    # Sem mês = mês atual em São Paulo
    year, m, _ = _resolve_month(month)

    return [
        _to_response(budget, budget.category.name)
        for budget in get_budgets_by_user(db, user_id, m, year)
    ]


def remove_user_budget(
    db: Session,
    user_id: int,
    budget_id: int,
):
    budget = get_budget_by_id(
        db,
        budget_id,
    )

    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orçamento não encontrado.",
        )

    if budget.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized",
        )

    delete_budget(
        db,
        budget_id,
    )

    return {"message": "Budget deleted"}


def check_category_budget(
    db: Session,
    user_id: int,
    category_id: int,
    month: int,
    year: int,
):
    budget = get_budget_by_category(
        db,
        user_id,
        category_id,
        month,
        year,
    )

    if not budget:
        return None

    return budget.monthly_limit


# =========================
# BUDGET SUMMARY (DASHBOARD)
# =========================

def get_user_budget_summary(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    """Situação de cada orçamento do mês e os totais (sem mês = mês atual).

    Economia: quando o mês fecha, a sobra de cada orçamento vira economia
    (negativa se estourou) e a do mês é o saldo líquido (sobras − estouros).
    Antes disso a sobra ainda pode ser gasta, então `savings` é None.
    """
    year, m, ref_month = _resolve_month(month)
    status_do_mes = month_status(year, m)
    fechado = status_do_mes == "closed"

    items = []
    total_limit = Decimal("0.00")
    total_spent = Decimal("0.00")

    for row in get_budget_spending(db, user_id, m, year, until=hoje_local()):
        limit = row.monthly_limit
        spent = row.spent or Decimal("0.00")
        percentage = (
            (spent / limit * Decimal("100")).quantize(CENTS)
            if limit > 0
            else Decimal("0.00")
        )

        items.append({
            "budget_id": row.budget_id,
            "category_id": row.category_id,
            "category_name": row.category_name,
            "monthly_limit": limit,
            "spent": spent,
            "remaining": limit - spent,
            "percentage": percentage,
            "status": budget_status(spent, limit, percentage),
            "savings": (limit - spent) if fechado else None,
        })
        total_limit += limit
        total_spent += spent

    return {
        "month": ref_month,
        "month_status": status_do_mes,
        "items": items,
        "totals": {
            "monthly_limit": total_limit,
            "spent": total_spent,
            "remaining": total_limit - total_spent,
            "savings": (total_limit - total_spent) if fechado else None,
        },
    }