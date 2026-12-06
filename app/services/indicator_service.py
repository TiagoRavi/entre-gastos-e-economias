import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.clock import hoje_local

from app.repositories.account_repository import get_accounts_by_user
from app.repositories.transaction_repository import get_all_transactions_by_user

from app.domain.indicators.balance_indicator import calculate_balance
from app.domain.indicators.expense_indicator import calculate_expenses_by_category
from app.domain.indicators.savings_indicator import calculate_savings_rate
from app.domain.indicators.projection_indicator import calculate_projection
from app.domain.indicators.monthly_cashflow_indicator import (
    calculate_monthly_cashflow,
)
from app.domain.indicators.top_expenses_indicator import calculate_top_expenses
from app.domain.indicators.top_incomes_indicator import calculate_top_incomes


_MES_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def _resolve_month(month: str | None = None) -> tuple[int, int, str]:
    if month:
        achou = _MES_RE.match(month.strip())
        if not achou:
            raise HTTPException(
                status_code=422,
                detail="Mês inválido. Use o formato AAAA-MM.",
            )
        year, m = int(achou.group(1)), int(achou.group(2))
    else:
        now = hoje_local()  # dia em São Paulo, não em UTC
        year = now.year
        m = now.month

    return year, m, f"{year}-{m:02d}"


def _resolve_period(
    month: str | None = None,
    start_month: str | None = None,
    end_month: str | None = None,
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Período pedido, como ((ano, mês) inicial, (ano, mês) final).

    Ou um mês só (month, ou o atual), ou um intervalo de meses
    (start_month e end_month, os dois inclusive).
    """
    if start_month is None and end_month is None:
        year, m, _ = _resolve_month(month)
        return (year, m), (year, m)

    if start_month is None or end_month is None:
        raise HTTPException(
            status_code=422,
            detail="Informe o mês inicial e o mês final do intervalo.",
        )

    if month:
        raise HTTPException(
            status_code=422,
            detail="Use month ou o intervalo (start_month e end_month), não os dois.",
        )

    start_year, start_m, _ = _resolve_month(start_month)
    end_year, end_m, _ = _resolve_month(end_month)

    if (start_year, start_m) > (end_year, end_m):
        raise HTTPException(
            status_code=422,
            detail="O mês inicial deve ser anterior ou igual ao final.",
        )

    return (start_year, start_m), (end_year, end_m)


def _period_keys(start: tuple[int, int], end: tuple[int, int]) -> dict:
    return {
        "month": f"{end[0]}-{end[1]:02d}",
        "start_month": f"{start[0]}-{start[1]:02d}",
        "end_month": f"{end[0]}-{end[1]:02d}",
    }


def _normalize_status(value) -> str:
    if value is None:
        return ""

    if hasattr(value, "value"):
        value = value.value

    return str(value).strip().lower()


def _normalize_transaction_type(value) -> str:
    if value is None:
        return ""

    if hasattr(value, "value"):
        value = value.value

    return str(value).strip().lower()


def _load_all_transactions(
    db: Session,
    user_id: int,
):
    # Transferências só movem dinheiro entre contas: não são receita nem despesa.
    # R1: confirmada com data futura só conta quando o dia chegar (igual ao
    # saldo das contas). Pendentes ficam: só entram em previsão.
    hoje = hoje_local()
    return [
        t
        for t in get_all_transactions_by_user(db, user_id)
        if getattr(t, "transfer_id", None) is None
        and not (
            _normalize_status(getattr(t, "status", None)) == "confirmed"
            and t.date > hoje
        )
    ]


def _load_monthly_transactions(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    transactions = _load_all_transactions(db, user_id)

    year, m, _ = _resolve_month(month)

    return [
        t
        for t in transactions
        if t.date.year == year and t.date.month == m
    ]


def _split_period(
    db: Session,
    user_id: int,
    month: str | None,
    start_month: str | None,
    end_month: str | None,
):
    """(transações do período, todas as transações, chaves do período)."""
    start, end = _resolve_period(month, start_month, end_month)
    all_transactions = _load_all_transactions(db, user_id)
    period_transactions = [
        t
        for t in all_transactions
        if start <= (t.date.year, t.date.month) <= end
    ]
    return period_transactions, all_transactions, _period_keys(start, end)


def _build_summary(transactions):
    confirmed_transactions = [
        t
        for t in transactions
        if _normalize_status(
            getattr(t, "status", None)
        ) == "confirmed"
    ]

    balance_data = calculate_balance(confirmed_transactions)

    income = balance_data.get(
        "income",
        Decimal("0.00"),
    )

    expense = balance_data.get(
        "expenses",
        Decimal("0.00"),
    )

    balance = balance_data.get(
        "balance",
        Decimal("0.00"),
    )

    result = income - expense

    return {
        "income": income,
        "expense": expense,
        "result": result,
        "balance": balance,
    }


def _build_income_by_category(transactions):
    incomes = [
        t
        for t in transactions
        if _normalize_transaction_type(t.type) == "income"
        and _normalize_status(
            getattr(t, "status", None)
        ) == "confirmed"
    ]

    grouped = defaultdict(
        lambda: Decimal("0.00")
    )

    for transaction in incomes:
        category_name = (
            transaction.category.name
            if getattr(transaction, "category", None)
            else "Sem categoria"
        )

        amount = Decimal(str(transaction.amount))

        grouped[category_name] += amount

    total = sum(
        grouped.values(),
        Decimal("0.00"),
    )

    items = [
        {
            "category_name": category_name,
            "total": amount,
            # percentual com 2 casas (ex.: 33.33)
            "percentage": (
                (amount / total * Decimal("100")).quantize(Decimal("0.01"))
                if total > Decimal("0.00")
                else Decimal("0.00")
            ),
        }
        for category_name, amount in sorted(
            grouped.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]

    return {
        "items": items,
        "total": total,
    }


def get_balance_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
    start_month: str | None = None,
    end_month: str | None = None,
):
    # "monthly" = o período pedido (um mês ou um intervalo de meses)
    period, all_transactions, keys = _split_period(
        db, user_id, month, start_month, end_month
    )

    return {
        **keys,
        "monthly": _build_summary(period),
        "accumulated": _build_summary(all_transactions),
    }


def get_expense_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
    start_month: str | None = None,
    end_month: str | None = None,
):
    # "monthly" = o período pedido (um mês ou um intervalo de meses)
    period, all_transactions, keys = _split_period(
        db, user_id, month, start_month, end_month
    )

    return {
        **keys,
        "monthly": calculate_expenses_by_category(period),
        "accumulated": calculate_expenses_by_category(all_transactions),
    }


def get_savings_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "monthly": calculate_savings_rate(
            monthly_transactions
        ),
        "accumulated": calculate_savings_rate(
            all_transactions
        ),
    }


def get_projection_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "monthly": calculate_projection(
            monthly_transactions
        ),
        "accumulated": calculate_projection(
            all_transactions
        ),
    }


def get_dashboard_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    accounts = get_accounts_by_user(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    recent_transactions = sorted(
        monthly_transactions,
        key=lambda t: t.date,
        reverse=True,
    )[:5]

    return {
        "month": ref_month,
        "monthly": _build_summary(
            monthly_transactions
        ),
        "accumulated": _build_summary(
            all_transactions
        ),
        "accounts": accounts,
        "recent_transactions": recent_transactions,
    }


def get_monthly_cashflow_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "monthly": calculate_monthly_cashflow(
            monthly_transactions,
            ref_month,
        ),
        "accumulated": calculate_monthly_cashflow(
            all_transactions,
            None,
        ),
    }


def get_top_expenses_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "monthly": calculate_top_expenses(
            monthly_transactions
        ),
        "accumulated": calculate_top_expenses(
            all_transactions
        ),
    }


def get_top_incomes_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    all_transactions = _load_all_transactions(
        db,
        user_id,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "monthly": calculate_top_incomes(
            monthly_transactions
        ),
        "accumulated": calculate_top_incomes(
            all_transactions
        ),
    }


def get_income_by_category_indicator(
    db: Session,
    user_id: int,
    month: str | None = None,
    start_month: str | None = None,
    end_month: str | None = None,
):
    # "monthly" = o período pedido (um mês ou um intervalo de meses)
    period, all_transactions, keys = _split_period(
        db, user_id, month, start_month, end_month
    )

    return {
        **keys,
        "monthly": _build_income_by_category(period),
        "accumulated": _build_income_by_category(all_transactions),
    }


def get_category_breakdown(
    db: Session,
    user_id: int,
    month: str | None = None,
):
    """Despesas e receitas por categoria de UM mês (mesmos números do
    dashboard: só confirmadas, sem transferências), carregando as
    transações uma vez só."""
    monthly_transactions = _load_monthly_transactions(
        db,
        user_id,
        month,
    )

    _, _, ref_month = _resolve_month(month)

    return {
        "month": ref_month,
        "expenses": calculate_expenses_by_category(monthly_transactions),
        "incomes": _build_income_by_category(monthly_transactions),
    }
