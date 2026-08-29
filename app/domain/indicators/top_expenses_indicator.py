from decimal import Decimal


def _normalize_transaction_type(value) -> str:
    if value is None:
        return ""

    if hasattr(value, "value"):
        value = value.value

    return str(value).strip().lower()


def _normalize_status(value) -> str:
    if value is None:
        return ""

    if hasattr(value, "value"):
        value = value.value

    return str(value).strip().lower()


def calculate_top_expenses(transactions, limit: int = 5):

    expenses = {}

    for t in transactions:
        if _normalize_transaction_type(t.type) != "expense":
            continue

        if _normalize_status(getattr(t, "status", None)) != "confirmed":
            continue

        if "transfer" in (t.description or "").lower():
            continue

        category_name = (
            t.category.name
            if getattr(t, "category", None)
            else "Sem categoria"
        )

        amount = Decimal(str(t.amount))

        expenses[category_name] = (
            expenses.get(category_name, Decimal("0.00"))
            + abs(amount)
        )

    sorted_expenses = sorted(
        expenses.items(),
        key=lambda x: x[1],
        reverse=True
    )

    total = sum(expenses.values(), Decimal("0.00"))

    return [
        {
            "category_name": category_name,
            "total": amount,
            "percentage": (
                (amount / total) * Decimal("100")
                if total > Decimal("0")
                else Decimal("0.00")
            ),
        }
        for category_name, amount in sorted_expenses[:limit]
    ]