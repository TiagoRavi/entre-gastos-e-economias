import { useEffect, useState } from "react"
import { api } from "../../../api/client"

type Budget = {
  id: number
  category_id: number
  category_name: string
  monthly_limit: number
  created_at: string
}

type BudgetSummary = {
  category_id: number
  category_name: string
  monthly_limit: number
  spent: number
  remaining: number
  percentage: number
}

const fetchBudgets = async (): Promise<Budget[]> => {
  const res = await api.get("/budgets/")
  return res.data
}

const fetchSummary = async (): Promise<BudgetSummary[]> => {
  const res = await api.get("/budgets/summary")
  return res.data
}

export function useBudgets() {

  const [budgets, setBudgets] = useState<Budget[]>([])
  const [summary, setSummary] = useState<BudgetSummary[]>([])

  const loadBudgets = async () => {

    setBudgets(await fetchBudgets())

  }

  const loadSummary = async () => {

    setSummary(await fetchSummary())

  }

  const createBudget = async (
    category_id: number,
    monthly_limit: number,
    month: number,
    year: number
  ) => {

    await api.post("/budgets/", {
      category_id,
      monthly_limit,
      month,
      year
    })

    await loadBudgets()
    await loadSummary()
  }

  const deleteBudget = async (id: number) => {

    await api.delete(`/budgets/${id}`)

    await loadBudgets()
    await loadSummary()
  }

  // Carga inicial: o estado é aplicado no callback da promise, não
  // de forma síncrona dentro do efeito (regra do React Compiler).
  useEffect(() => {

    fetchBudgets()
      .then(setBudgets)
      .catch((error) => console.error("Erro ao carregar orçamentos", error))
    fetchSummary()
      .then(setSummary)
      .catch((error) => console.error("Erro ao carregar resumo", error))

  }, [])

  return {
    budgets,
    summary,
    createBudget,
    deleteBudget
  }
}