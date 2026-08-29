from decimal import Decimal


def calculate_balance(transactions):

    income = Decimal("0.00")
    expenses = Decimal("0.00")

    for t in transactions:

        # ignora transferências
        if "transfer" in (t.description or "").lower():
            continue

        amount = Decimal(str(t.amount))

        if t.type == "income":
            income += amount

        elif t.type == "expense":
            expenses += abs(amount))

    balance = income - expenses

    return {
        "income": income,
        "expenses": expenses,
        "balance": balance
    }