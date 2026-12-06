import { useEffect, useState } from "react"
import { dashboardService } from "../services/dashboardService"
import type {
  CategoryBreakdown,
  Scope,
  ScopedResponse,
  SummaryData
} from "../types/dashboard.types"

type Data = {
  balance: ScopedResponse<SummaryData>
  expenses: ScopedResponse<CategoryBreakdown>
  incomes: ScopedResponse<CategoryBreakdown>
}

const fetchAll = async (month: string | null): Promise<Data> => {
  const [balance, expenses, incomes] = await Promise.all([
    dashboardService.getBalance(month),
    dashboardService.getExpensesByCategory(month),
    dashboardService.getIncomeByCategory(month)
  ])
  return { balance, expenses, incomes }
}

export const useDashboard = () => {
  // null = deixa a API escolher o mês (atual, no fuso de São Paulo)
  const [requestedMonth, setMonth] = useState<string | null>(null)
  const [scope, setScope] = useState<Scope>("monthly")
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState(false)

  // Cada resposta traz os dois escopos: trocar o escopo não refaz a busca.
  useEffect(() => {
    let ignore = false
    fetchAll(requestedMonth)
      .then((result) => {
        if (ignore) return
        setData(result)
        setError(false)
      })
      .catch((err) => {
        if (ignore) return
        console.error("Erro ao carregar indicadores", err)
        setError(true)
      })
    return () => {
      ignore = true
    }
  }, [requestedMonth])

  return {
    // Mês exibido: o que a API respondeu
    month: data?.balance.month ?? requestedMonth,
    setMonth,
    scope,
    setScope,
    loading: data === null && !error,
    error,
    balance: data ? data.balance[scope] : null,
    expenses: data ? data.expenses[scope] : null,
    incomes: data ? data.incomes[scope] : null
  }
}
