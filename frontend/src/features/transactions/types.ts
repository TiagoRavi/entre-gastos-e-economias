import type { DecimalString } from "../../shared/utils/money"

export type TransactionType = "income" | "expense"
export type TransactionStatus = "pending" | "confirmed"

export type Account = {
  id: number
  name: string
}

export type Category = {
  id: number
  name: string
  type: TransactionType
}

export type Transaction = {
  id: number
  account_id: number
  category_id: number | null
  type: TransactionType
  amount: DecimalString // com sinal: despesa vem negativa
  description: string | null
  date: string // AAAA-MM-DD
  status: TransactionStatus
  transfer_id?: string | null
}
