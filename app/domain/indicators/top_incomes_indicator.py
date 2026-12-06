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


def calculate_top_incomes(transactions, limit: int = 5):

    grouped = {}

    for t in transactions:
        if _normalize_transaction_type(t.type) != "income":
            continue

        if _normalize_status(getattr(t, "status", None)) != "confirmed":
            continue

        amount = Decimal(str(t.amount))

        if amount <= Decimal("0.00"):
            continue

        category_name = (
            t.category.name
            if getattr(t, "category", None)
            else "Sem categoria"
        )

        grouped[category_name] = (
            grouped.get(category_name, Decimal("0.00"))
            + amount
        )

    total = sum(grouped.values(), Decimal("0.00"))

    result = [
        {
            "category_name": category_name,
            "total": amount,
            "percentage": (
                ((amount / total) * Decimal("100")).quantize(Decimal("0.01"))
                if total > Decimal("0.00")
                else Decimal("0.00")
            ),
        }
        for category_name, amount in grouped.items()
    ]

    result.sort(
        key=lambda x: x["total"],
        reverse=True
    )

    return result[:limit]