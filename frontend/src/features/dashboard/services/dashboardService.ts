import { api } from "../../../api/client"
import type {
  CashflowItem,
  CategoryBreakdown,
  ScopedResponse,
  SummaryData
} from "../types/dashboard.types"

// Sem mês, a API usa o mês atual (no fuso de São Paulo).
const params = (month?: string | null) => (month ? { month } : undefined)

export const dashboardService = {
  async getBalance(month?: string | null): Promise<ScopedResponse<SummaryData>> {
    const response = await api.get("/indicators/balance", { params: params(month) })
    return response.data
  },

  // "accumulated" traz todos os meses; "monthly", só o mês pedido.
  async getMonthlyCashflow(month?: string | null): Promise<ScopedResponse<CashflowItem[]>> {
    const response = await api.get("/indicators/monthly-cashflow", { params: params(month) })
    return response.data
  },

  async getExpensesByCategory(month?: string | null): Promise<ScopedResponse<CategoryBreakdown>> {
    const response = await api.get("/indicators/expenses-by-category", { params: params(month) })
    return response.data
  },

  async getIncomeByCategory(month?: string | null): Promise<ScopedResponse<CategoryBreakdown>> {
    const response = await api.get("/indicators/income-by-category", { params: params(month) })
    return response.data
  }
}
