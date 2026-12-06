import { useEffect, useState } from "react"
import { dashboardService } from "../services/dashboardService"
import type { Period } from "../services/dashboardService"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { shiftMonth } from "../../../shared/utils/months"
import type {
  CategoryBreakdown,
  MonthRange,
  PeriodMode,
  PeriodResponse,
  SummaryData
} from "../types/dashboard.types"

type Data = {
  balance: PeriodResponse<SummaryData>
  expenses: PeriodResponse<CategoryBreakdown>
  incomes: PeriodResponse<CategoryBreakdown>
}

const fetchAll = async (period: Period): Promise<Data> => {
  const [balance, expenses, incomes] = await Promise.all([
    dashboardService.getBalance(period),
    dashboardService.getExpensesByCategory(period),
    dashboardService.getIncomeByCategory(period)
  ])
  return { balance, expenses, incomes }
}

export const useDashboard = () => {
  const [mode, setModeState] = useState<PeriodMode>("month")
  // null = deixa a API escolher o mês (atual, no fuso de São Paulo)
  const [requestedMonth, setMonth] = useState<string | null>(null)
  const [requestedRange, setRange] = useState<MonthRange | null>(null)
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState<string | null>(null)

  // "Mês" e "Desde o início" usam a mesma resposta (ela traz os dois
  // escopos); só o intervalo pede outra busca.
  const rangeKey = mode === "range" && requestedRange ? `${requestedRange.start}:${requestedRange.end}` : null

  useEffect(() => {
    let ignore = false
    const [start, end] = rangeKey ? rangeKey.split(":") : []
    const period: Period = rangeKey ? { start, end } : requestedMonth
    fetchAll(period)
      .then((result) => {
        if (ignore) return
        setData(result)
        setError(null)
      })
      .catch((err) => {
        if (ignore) return
        console.error("Erro ao carregar indicadores", err)
        setError(apiErrorMessage(err, "Não foi possível carregar os indicadores."))
      })
    return () => {
      ignore = true
    }
  }, [requestedMonth, rangeKey])

  // Mês exibido: o que a API respondeu (no intervalo, o último mês)
  const month = data?.balance.month ?? requestedMonth

  const setMode = (next: PeriodMode) => {
    // Primeiro intervalo: os 3 meses até o mês que estava na tela
    if (next === "range" && !requestedRange && month) {
      setRange({ start: shiftMonth(month, -2), end: month })
    }
    // Voltando ao mês: o último mês do intervalo
    if (next === "month" && mode === "range" && requestedRange) {
      setMonth(requestedRange.end)
    }
    setModeState(next)
  }

  const scope = mode === "all" ? "accumulated" : "monthly"
  // Limites que a API devolveu; enquanto a busca do intervalo não volta,
  // mostra o que foi pedido.
  const range: MonthRange | null =
    mode === "range"
      ? requestedRange
      : data
        ? { start: data.balance.start_month, end: data.balance.end_month }
        : null

  return {
    mode,
    setMode,
    month,
    setMonth,
    range,
    setRange,
    loading: data === null && !error,
    error,
    balance: data ? data.balance[scope] : null,
    expenses: data ? data.expenses[scope] : null,
    incomes: data ? data.incomes[scope] : null
  }
}
