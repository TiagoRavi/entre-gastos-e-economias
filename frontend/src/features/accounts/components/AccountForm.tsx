import { useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { parseBRLInput } from "../../../shared/utils/money"
import { ACCOUNT_TYPES } from "../types"
import type { AccountType } from "../types"

interface Props {
  onCreated: () => void
}

export default function AccountForm({ onCreated }: Props) {
  const [name, setName] = useState("")
  const [type, setType] = useState<AccountType>("bank")
  const [initialBalance, setInitialBalance] = useState("")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()

    // Vazio = 0; aceita sinal de menos (cartão que já começa devendo)
    const balance = initialBalance.trim() ? parseBRLInput(initialBalance, true) : "0"
    if (balance === null) {
      setError("Informe o saldo inicial no formato 1.234,56 (ou -1.234,56).")
      return
    }

    setSaving(true)
    setError(null)
    try {
      // Nome e tipo são validados pela API; saldo vai como texto, sem float.
      await api.post("/accounts/", { name, type, initial_balance: balance })
      setName("")
      setInitialBalance("")
      onCreated()
    } catch (err) {
      setError(apiErrorMessage(err, "Não foi possível criar a conta."))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card account-form" onSubmit={submit} noValidate>
      <h3>Nova conta</h3>

      <div className="form-group">
        <label htmlFor="account-name">Nome</label>
        <input
          id="account-name"
          placeholder="Ex.: Nubank"
          maxLength={100}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </div>

      <div className="form-group">
        <label htmlFor="account-type">Tipo</label>
        <select id="account-type" value={type} onChange={(e) => setType(e.target.value as AccountType)}>
          {ACCOUNT_TYPES.map((t) => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label htmlFor="account-balance">Saldo inicial (R$)</label>
        <input
          id="account-balance"
          type="text"
          inputMode="decimal"
          placeholder="0,00"
          value={initialBalance}
          onChange={(e) => setInitialBalance(e.target.value)}
          aria-describedby="account-balance-help"
        />
        <span id="account-balance-help" className="accounts-hint">
          Use valor negativo se a conta já começa devendo.
        </span>
      </div>

      {error && <p className="accounts-alert" role="alert">{error}</p>}

      <button type="submit" className="button-primary" disabled={saving}>
        {saving ? "Criando…" : "Criar conta"}
      </button>
    </form>
  )
}
