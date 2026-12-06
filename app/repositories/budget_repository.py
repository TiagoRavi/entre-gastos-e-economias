from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction


def create_budget(
    db: Session,
    user_id: int,
    category_id: int,
    monthly_limit: Decimal,
    month: int,
    year: int,
) -> Budget:
    budget = Budget(
        user_id=user_id,
        category_id=category_id,
        monthly_limit=monthly_limit,
        month=month,
        year=year,
    )

    db.add(budget)
    db.commit()
    db.refresh(budget)

    return (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.id == budget.id)
        .first()
    )


def get_budgets_by_user(
    db: Session,
    user_id: int,
    month: int,
    year: int,
):
    return (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.year == year,
        )
        .join(Category, Category.id == Budget.category_id)
        .order_by(Category.name)
        .all()
    )


def get_budget_by_id(
    db: Session,
    budget_id: int,
):
    return (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.id == budget_id)
        .first()
    )


def get_budget_by_category(
    db: Session,
    user_id: int,
    category_id: int,
    month: int,
    year: int,
):
    return (
        db.query(Budget)
        .filter(
            Budget.user_id == user_id,
            Budget.category_id == category_id,
            Budget.month == month,
            Budget.year == year,
        )
        .first()
    )


def delete_budget(
    db: Session,
    budget_id: int,
):
    budget = (
        db.query(Budget)
        .filter(Budget.id == budget_id)
        .first()
    )

    if not budget:
        return None

    db.delete(budget)
    db.commit()

    return budget


# =========================
# GASTO POR ORÇAMENTO NO MÊS
# =========================

def get_budget_spending(
    db: Session,
    user_id: int,
    month: int,
    year: int,
    until: date,
):
    """Uma linha por orçamento do mês: limite e gasto da categoria.

    Gasto = despesas confirmadas da categoria no mês, sem transferências,
    com data até `until` (hoje): confirmada futura só conta no dia (R1).
    """
    spent = func.coalesce(
        func.sum(func.abs(Transaction.amount)),
        Decimal("0.00"),
    ).label("spent")

    return (
        db.query(
            Budget.id.label("budget_id"),
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            Budget.monthly_limit,
            spent,
        )
        .join(Category, Category.id == Budget.category_id)
        .outerjoin(
            Transaction,
            (Transaction.category_id == Category.id)
            & (Transaction.user_id == user_id)
            & (Transaction.type == "expense")
            & (Transaction.status == "confirmed")
            & (Transaction.transfer_id.is_(None))
            & (Transaction.date <= until)
            & (func.extract("month", Transaction.date) == month)
            & (func.extract("year", Transaction.date) == year),
        )
        .filter(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.year == year,
        )
        .group_by(Budget.id, Category.id, Category.name, Budget.monthly_limit)
        .order_by(Category.name)
        .all()
    )
