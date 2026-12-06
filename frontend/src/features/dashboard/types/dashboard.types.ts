// Tipos do dashboard, espelhando o contrato de /api/v1/indicators/*.
// Dinheiro chega como string decimal ("1115.45"): formate com formatBRL
// (shared/utils/money.ts), sem converter para float.
import type { DecimalString } from "../../../shared/utils/money"

export type Scope = "monthly" | "accumulated"

// Resposta padrão dos indicadores: o mês pedido e os dois escopos.
export interface ScopedResponse<T> {
  month: string // "AAAA-MM"
  monthly: T
  accumulated: T // desde o início
}

// /indicators/balance
export interface SummaryData {
  income: DecimalString
  expense: DecimalString
  result: DecimalString
  balance: DecimalString
}

// /indicators/monthly-cashflow
export interface CashflowItem {
  month: string
  income: DecimalString
  expense: DecimalString
}

// /indicators/expenses-by-category e /indicators/income-by-category
export interface CategoryTotal {
  category_name: string
  total: DecimalString
  percentage: DecimalString // 2 casas, calculado pela API
}

export interface CategoryBreakdown {
  items: CategoryTotal[]
  total: DecimalString
}
