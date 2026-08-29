from collections import defaultdict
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


def calculate_expenses_by_category(transactions):
    grouped = defaultdict(lambda: Decimal("0.00"))

    for transaction in transactions:
        if _normalize_transaction_type(transaction.type) != "expense":
            continue

        if _normalize_status(getattr(transaction, "status", None)) != "confirmed":
            continue

        if "transfer" in (transaction.description or "").lower():
            continue

        category_name = (
            transaction.category.name
            if getattr(transaction, "category", None)
            else "Sem categoria"
        )

        amount = Decimal(str(transaction.amount))
        grouped[category_name] += abs(amount)

    total = sum(grouped.values(), Decimal("0.00"))

    items = [
        {
            "category_name": category_name,
            "total": amount,
            "percentage": (
                (amount / total) * Decimal("100")
                if total > Decimal("0")
                else Decimal("0.00")
            ),
        }
        for category_name, amount in sorted(
            grouped.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]

    return {
        "items": items,
        "total": total,
    }