import { useCallback, useEffect, useState } from "react"
import { api } from "../../../api/client"
import type { DecimalString } from "../../../shared/utils/money"
import type { Account } from "../types"

type Summary = { accounts: Account[]; total_balance: DecimalString }

// Contas ativas e o total, ambos calculados pela API.
const fetchSummary = async (): Promise<Summary> => {
  const response = await api.get("/accounts/summary")
  return response.data
}

export const useAccounts = () => {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)

  // Carga inicial: o estado é aplicado no callback da promise, não
  // de forma síncrona dentro do efeito (regra do React Compiler).
  useEffect(() => {
    fetchSummary()
      .then(setSummary)
      .catch((err) => {
        console.error("Erro ao buscar contas", err)
        setError(true)
      })
      .finally(() => setLoading(false))
  }, [])

  const refresh = useCallback(async () => {
    try {
      setSummary(await fetchSummary())
      setError(false)
    } catch (err) {
      console.error("Erro ao buscar contas", err)
      setError(true)
    }
  }, [])

  return {
    accounts: summary?.accounts ?? [],
    totalBalance: summary?.total_balance ?? null,
    loading,
    error,
    refresh
  }
}
