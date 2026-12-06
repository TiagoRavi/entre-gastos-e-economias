# app/indicators/savings_indicator.py

from decimal import Decimal


def calculate_savings_rate(transactions):
    """Taxa de poupança = (receitas - despesas) / receitas.

    Regra R1: só transações confirmadas contam. As despesas são gravadas
    negativas, por isso entram em valor absoluto.
    """

    total_income = Decimal("0.00")
    total_expenses = Decimal("0.00")

    for transaction in transactions:

        if transaction.status != "confirmed":
            continue

        amount = Decimal(str(transaction.amount))

        if transaction.type == "income":
            total_income += amount

        elif transaction.type == "expense":
            total_expenses += abs(amount)

    if total_income == 0:
        return {
            "income": total_income,
            "expenses": total_expenses,
            "savings_rate": Decimal("0")
        }

    savings_rate = (total_income - total_expenses) / total_income

    return {
        "income": total_income,
        "expenses": total_expenses,
        "savings_rate": savings_rate
    }
