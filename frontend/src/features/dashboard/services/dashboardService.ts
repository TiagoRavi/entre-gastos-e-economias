import { api } from "../../../api/client"
import type {
  CashflowItem,
  CategoryBreakdown,
  MonthRange,
  PeriodResponse,
  ScopedResponse,
  SummaryData
} from "../types/dashboard.types"

// Um mês ("AAAA-MM") ou um intervalo de meses; nada = mês atual
// (a API decide, no fuso de São Paulo).
export type Period = string | MonthRange | null | undefined

const params = (period: Period) => {
  if (!period) return undefined
  if (typeof period === "string") return { month: period }
  return { start_month: period.start, end_month: period.end }
}

export const dashboardService = {
  async getBalance(period?: Period): Promise<PeriodResponse<SummaryData>> {
    const response = await api.get("/indicators/balance", { params: params(period) })
    return response.data
  },

  // "accumulated" traz todos os meses; "monthly", só o mês pedido.
  async getMonthlyCashflow(month?: string | null): Promise<ScopedResponse<CashflowItem[]>> {
    const response = await api.get("/indicators/monthly-cashflow", { params: params(month) })
    return response.data
  },

  async getExpensesByCategory(period?: Period): Promise<PeriodResponse<CategoryBreakdown>> {
    const response = await api.get("/indicators/expenses-by-category", { params: params(period) })
    return response.data
  },

  async getIncomeByCategory(period?: Period): Promise<PeriodResponse<CategoryBreakdown>> {
    const response = await api.get("/indicators/income-by-category", { params: params(period) })
    return response.data
  }
}
