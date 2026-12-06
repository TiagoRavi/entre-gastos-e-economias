import { useEffect, useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { formatBRL, isNegative } from "../../../shared/utils/money"
import AccountEditModal from "../components/AccountEditModal"
import AccountForm from "../components/AccountForm"
import AccountList from "../components/AccountList"
import ArchivedAccounts from "../components/ArchivedAccounts"
import MonthlyMovementChart from "../../../shared/components/charts/MonthlyMovementChart"
import { useAccounts } from "../hooks/useAccounts"
import type { Account } from "../types"
import "../accounts.css"

const fetchArchived = async (): Promise<Account[]> => {
  const response = await api.get("/accounts/archived")
  return response.data
}

export default function Accounts() {
  // Contas ativas e total vêm prontos da API.
  const { accounts, totalBalance, loading, error, refresh } = useAccounts()
  const [archived, setArchived] = useState<Account[]>([])
  const [editing, setEditing] = useState<Account | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    fetchArchived()
      .then(setArchived)
      .catch((err) => console.error("Erro ao carregar contas arquivadas", err))
  }, [])

  const reloadAll = async () => {
    await refresh()
    try {
      setArchived(await fetchArchived())
    } catch (err) {
      console.error("Erro ao carregar contas arquivadas", err)
    }
  }

  const deleteAccount = async (account: Account) => {
    const ok = confirm(
      `Excluir a conta "${account.name}"?\n\n` +
      "Se ela tiver transações, será ARQUIVADA: some da lista, mas o histórico fica " +
      "e dá para reativar depois. Se não tiver, é apagada de vez."
    )
    if (!ok) return

    setNotice(null)
    setActionError(null)
    try {
      const res = await api.delete(`/accounts/${account.id}`)
      setNotice(
        res.data?.result === "archived"
          ? `"${account.name}" foi arquivada (tinha transações). Está em "Contas arquivadas".`
          : `"${account.name}" foi excluída.`
      )
      await reloadAll()
    } catch (err) {
      setActionError(apiErrorMessage(err, "Não foi possível excluir a conta."))
    }
  }

  const unarchive = async (account: Account) => {
    setNotice(null)
    setActionError(null)
    try {
      await api.post(`/accounts/${account.id}/unarchive`)
      setNotice(`"${account.name}" foi reativada.`)
      await reloadAll()
    } catch (err) {
      setActionError(apiErrorMessage(err, "Não foi possível reativar a conta."))
    }
  }

  return (
    <div className="accounts-page">
      <header>
        <h1 style={{ margin: 0 }}>Contas</h1>
        <p className="accounts-hint" style={{ fontSize: 14 }}>
          Saldos atuais: saldo inicial mais as transações confirmadas até hoje.
        </p>
      </header>

      <section className="card accounts-total" aria-label="Saldo total">
        <span>Saldo total</span>
        <strong className={totalBalance && isNegative(totalBalance) ? "is-negative" : undefined}>
          {totalBalance !== null ? formatBRL(totalBalance) : "—"}
        </strong>
        <span className="accounts-hint">
          {accounts.length} {accounts.length === 1 ? "conta ativa" : "contas ativas"}
        </span>
      </section>

      {error && <p className="accounts-alert" role="alert">Não foi possível carregar as contas.</p>}
      {actionError && <p className="accounts-alert" role="alert">{actionError}</p>}
      {notice && <p className="accounts-notice" role="status">{notice}</p>}

      <div className="accounts-layout">
        <AccountList accounts={accounts} loading={loading} onEdit={setEditing} onDelete={deleteAccount} />
        <AccountForm onCreated={reloadAll} />
      </div>

      <MonthlyMovementChart />

      <ArchivedAccounts accounts={archived} onUnarchive={unarchive} />

      {editing && (
        <AccountEditModal
          key={editing.id}
          account={editing}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            setEditing(null)
            await reloadAll()
          }}
        />
      )}
    </div>
  )
}
