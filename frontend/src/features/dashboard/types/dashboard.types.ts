// Tipos do dashboard, espelhando o contrato de /api/v1/indicators/*.
// Dinheiro chega como string decimal ("1115.45"): formate com formatBRL
// (shared/utils/money.ts), sem converter para float.
import type { DecimalString } from "../../../shared/utils/money"

export type Scope = "monthly" | "accumulated"

// Modos do seletor: um mês, um intervalo de meses, ou desde o início.
export type PeriodMode = "month" | "range" | "all"

// Intervalo de meses, inclusive ("AAAA-MM")
export interface MonthRange {
  start: string
  end: string
}

// Resposta padrão dos indicadores: o período pedido e os dois escopos.
export interface ScopedResponse<T> {
  month: string // "AAAA-MM" (no intervalo, o último mês)
  monthly: T // o período pedido: um mês ou o intervalo
  accumulated: T // desde o início
}

// Saldo e categorias também aceitam intervalo e devolvem os limites.
export interface PeriodResponse<T> extends ScopedResponse<T> {
  start_month: string
  end_month: string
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
