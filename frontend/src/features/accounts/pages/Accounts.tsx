import { useEffect, useState } from "react"
import { api } from "../../../api/client"
import AccountForm from "../components/AccountForm"
import AccountList from "../components/AccountList"
import MonthlyMovementChart from "../components/MonthlyMovementChart"

export interface Account {
  id: number
  name: string
  type: string
  initial_balance: number | string
  balance: number | string
}

const fetchAccounts = async (): Promise<Account[]> => {
  const response = await api.get("/accounts/")
  return response.data
}

export default function Accounts() {

  const [accounts, setAccounts] = useState<Account[]>([])

  const loadAccounts = async () => {

    try {

      setAccounts(await fetchAccounts())

    } catch (error) {

      console.error("Erro ao carregar contas", error)

    }

  }

  // Carga inicial: o estado é aplicado no callback da promise, não
  // de forma síncrona dentro do efeito (regra do React Compiler).
  useEffect(() => {
    fetchAccounts()
      .then(setAccounts)
      .catch((error) => console.error("Erro ao carregar contas", error))
  }, [])

  const createAccount = async (data: {
    name: string
    type: string
    initial_balance: number
  }) => {

    try {

      await api.post("/accounts/", data)

      await loadAccounts()

    } catch (error) {

      console.error("Erro ao criar conta", error)

    }

  }

  const deleteAccount = async (id: number) => {

    if (!confirm("Excluir esta conta? Se ela tiver transações, será arquivada: some da lista, mas o histórico é mantido.")) return

    try {

      await api.delete(`/accounts/${id}`)

      await loadAccounts()

    } catch (error) {

      console.error("Erro ao deletar conta", error)

    }

  }

  // Saldo atual (R1: inicial + confirmadas até hoje), calculado pela API.
  const totalBalance = accounts.reduce(
    (acc, account) => acc + Number(account.balance || 0),
    0
  )

      return (

    <div className="accounts-page">

      <h1 className="page-title">
        Contas
      </h1>

      <div className="accounts-top-grid">

        <AccountList
          accounts={accounts}
          deleteAccount={deleteAccount}
          totalBalance={totalBalance}
        />

        <MonthlyMovementChart />

      </div>

      <div style={{ marginTop: 20 }}>
        <AccountForm createAccount={createAccount} />
      </div>

    </div>

  )

}