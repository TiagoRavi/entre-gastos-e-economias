# app/constants/account_types.py
# Tipos de conta aceitos pela API (os mesmos da tela). Manter em sincronia
# com AccountType em app/schemas/account_schema.py.

ACCOUNT_TYPE_BANK = "bank"
ACCOUNT_TYPE_CASH = "cash"
ACCOUNT_TYPE_CREDIT_CARD = "credit_card"
ACCOUNT_TYPE_SAVINGS = "savings"


ACCOUNT_TYPES = {
    ACCOUNT_TYPE_BANK,
    ACCOUNT_TYPE_CASH,
    ACCOUNT_TYPE_CREDIT_CARD,
    ACCOUNT_TYPE_SAVINGS,
}
