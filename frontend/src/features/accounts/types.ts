import type { DecimalString } from "../../shared/utils/money"

export type AccountType = "bank" | "cash" | "credit_card" | "savings"

export type Account = {
  id: number
  name: string
  type: AccountType
  initial_balance: DecimalString
  balance: DecimalString // saldo atual, calculado pela API (R1)
  archived_at?: string | null
}

// Tipos aceitos pela API, na ordem do formulário.
export const ACCOUNT_TYPES: { value: AccountType; label: string; icon: string }[] = [
  { value: "bank", label: "Banco", icon: "🏦" },
  { value: "credit_card", label: "Cartão de crédito", icon: "💳" },
  { value: "savings", label: "Poupança", icon: "🐷" },
  { value: "cash", label: "Dinheiro", icon: "💵" }
]

export const accountTypeInfo = (type: string) =>
  ACCOUNT_TYPES.find((t) => t.value === type) ?? { value: type, label: "Outro", icon: "💼" }
