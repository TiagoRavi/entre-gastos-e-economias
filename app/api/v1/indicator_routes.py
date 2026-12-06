from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.services.indicator_service import (
    get_balance_indicator,
    get_expense_indicator,
    get_savings_indicator,
    get_projection_indicator,
    get_monthly_cashflow_indicator,
    get_top_expenses_indicator,
    get_top_incomes_indicator,
    get_income_by_category_indicator,
)

def _decimais_como_texto(valor):
    """Decimal vira string ("1234.50"), como no resto da API.

    Estas rotas não têm response_model, e sem isso o FastAPI converteria
    Decimal em número JSON (float no navegador). Regra: dinheiro nunca é float.
    """
    if isinstance(valor, Decimal):
        return format(valor, "f")
    if isinstance(valor, dict):
        return {k: _decimais_como_texto(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_decimais_como_texto(v) for v in valor]
    return valor


router = APIRouter(
    prefix="/indicators",
    tags=["Indicators"]
)


@router.get("/balance")
def get_balance(
    month: Optional[str] = Query(None),
    start_month: Optional[str] = Query(None),
    end_month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_balance_indicator(
        db,
        current_user.id,
        month=month,
        start_month=start_month,
        end_month=end_month,
    ))


@router.get("/expenses-by-category")
def get_expenses_by_category(
    month: Optional[str] = Query(None),
    start_month: Optional[str] = Query(None),
    end_month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_expense_indicator(
        db,
        current_user.id,
        month=month,
        start_month=start_month,
        end_month=end_month,
    ))


@router.get("/savings-rate")
def get_savings_rate(
    month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_savings_indicator(
        db,
        current_user.id,
        month=month
    ))


@router.get("/projection")
def get_projection(
    month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_projection_indicator(
        db,
        current_user.id,
        month=month
    ))


@router.get("/monthly-cashflow")
def monthly_cashflow(
    month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_monthly_cashflow_indicator(
        db,
        current_user.id,
        month=month
    ))


@router.get("/top-expenses")
def top_expenses(
    month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_top_expenses_indicator(
        db,
        current_user.id,
        month=month
    ))


@router.get("/top-incomes")
def top_incomes(
    month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_top_incomes_indicator(
        db,
        current_user.id,
        month=month
    ))


@router.get("/income-by-category")
def income_by_category(
    month: Optional[str] = Query(None),
    start_month: Optional[str] = Query(None),
    end_month: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return _decimais_como_texto(get_income_by_category_indicator(
        db,
        current_user.id,
        month=month,
        start_month=start_month,
        end_month=end_month,
    ))