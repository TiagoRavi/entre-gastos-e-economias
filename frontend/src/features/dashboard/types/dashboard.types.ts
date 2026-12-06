// Tipos do dashboard, espelhando o contrato de /api/v1/indicators/*.
// A API serializa Decimal como string ("1115.45"): use Number(...) antes de
// somar ou formatar.
export type Money = number | string

export interface Period {
  month?: string
  start_month?: string
  end_month?: string
}

// Resposta padrão dos indicadores: o mês pedido e os dois escopos.
export interface ScopedResponse<T> {
  month: string
  monthly: T
  accumulated: T
}

// /indicators/balance
export interface SummaryData {
  income: Money
  expense: Money
  result: Money
  balance: Money
}

// /indicators/monthly-cashflow (item como vem da API)
export interface CashflowApiItem {
  month: string
  income: Money
  expense: Money
}

// Item já convertido para o gráfico de linhas
export interface Cashflow {
  month: string
  income: number
  expense: number
}

// /indicators/expenses-by-category e /indicators/income-by-category
export interface CategoryTotal {
  category_name: string
  total: Money
  percentage: Money
}

export interface PieCategoryData {
  items: CategoryTotal[]
  total: Money
}

export interface PieData {
  name: string
  value: number
}

export interface Category {
  id: number
  name: string
}

// /indicators/top-expenses e /indicators/top-incomes
export interface TopItem {
  category_name?: string
  category?: string
  description?: string
  total?: Money
  amount?: Money
  percentage?: Money
}
