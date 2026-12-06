import { useEffect, useState } from "react"
import axios from "axios"
import { api } from "../../../api/client"
import type { DecimalString } from "../../../shared/utils/money"

// Situação decidida pelo backend; a tela só exibe.
export type BudgetStatus = "ok" | "attention" | "exceeded"

// closed = mês já passou; open = mês atual; future = mês que ainda vem.
export type MonthStatus = "closed" | "open" | "future"

export type BudgetItem = {
  budget_id: number
  category_id: number
  category_name: string
  monthly_limit: DecimalString
  spent: DecimalString
  remaining: DecimalString
  percentage: DecimalString
  status: BudgetStatus
  // Só em mês fechado: a sobra virou economia (negativa se estourou)
  savings: DecimalString | null
}

export type BudgetSummary = {
  month: string // "AAAA-MM"
  month_status: MonthStatus
  items: BudgetItem[]
  totals: {
    monthly_limit: DecimalString
    spent: DecimalString
    remaining: DecimalString
    // Só em mês fechado: sobras − estouros
    savings: DecimalString | null
  }
}

// Sem mês, a API usa o mês atual (no fuso de São Paulo).
const fetchSummary = async (month: string | null): Promise<BudgetSummary> => {
  const res = await api.get("/budgets/summary", {
    params: month ? { month } : undefined
  })
  return res.data
}

// Mensagem de erro da API ("detail" já vem em pt-BR) ou uma genérica.
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === "string") return detail
    if (error.response?.status === 422) return "Verifique os valores informados."
  }
  return fallback
}

export function useBudgets() {
  // null = deixa a API escolher o mês (atual)
  const [month, setMonth] = useState<string | null>(null)
  const [summary, setSummary] = useState<BudgetSummary | null>(null)
  const [loadError, setLoadError] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let ignore = false // resposta de um mês que já não está na tela

    fetchSummary(month)
      .then((data) => {
        if (ignore) return
        setSummary(data)
        setLoadError(false)
      })
      .catch((error) => {
        if (ignore) return
        console.error("Erro ao carregar orçamentos", error)
        setLoadError(true)
      })

    return () => {
      ignore = true
    }
  }, [month, reloadKey])

  const reload = () => setReloadKey((k) => k + 1)

  // Cria no mês que está na tela
  const createBudget = async (category_id: number, monthly_limit: DecimalString) => {
    if (!summary) return
    const [year, m] = summary.month.split("-")

    await api.post("/budgets/", {
      category_id,
      monthly_limit, // string: o backend converte para Decimal
      month: Number(m),
      year: Number(year)
    })
    reload()
  }

  const deleteBudget = async (id: number) => {
    await api.delete(`/budgets/${id}`)
    reload()
  }

  return {
    summary,
    loadError,
    // Mês exibido: o que a API respondeu (no início, o mês atual dela)
    month: summary?.month ?? month,
    setMonth,
    createBudget,
    deleteBudget
  }
}
