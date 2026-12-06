import { useState } from "react"
import { api } from "../../../api/client"
import { useEscapeKey } from "../../../shared/hooks/useEscapeKey"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { formatBRL } from "../../../shared/utils/money"
import { ACCOUNT_TYPES } from "../types"
import type { Account, AccountType } from "../types"

interface Props {
  account: Account
  onClose: () => void
  onSaved: () => void
}

export default function AccountEditModal({ account, onClose, onSaved }: Props) {
  const [name, setName] = useState(account.name)
  const [type, setType] = useState<AccountType>(account.type)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEscapeKey(onClose)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await api.put(`/accounts/${account.id}`, { name, type })
      onSaved()
    } catch (err) {
      setError(apiErrorMessage(err, "Não foi possível salvar a conta."))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-container"
        role="dialog"
        aria-modal="true"
        aria-labelledby="account-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <h2 id="account-modal-title">Editar conta</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Fechar">✕</button>
        </div>

        <form onSubmit={submit} noValidate>
          <div className="modal-grid">
            <div className="form-group">
              <label htmlFor="edit-account-name">Nome</label>
              <input
                id="edit-account-name"
                maxLength={100}
                autoFocus
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="edit-account-type">Tipo</label>
              <select id="edit-account-type" value={type} onChange={(e) => setType(e.target.value as AccountType)}>
                {ACCOUNT_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
          </div>

          <p className="accounts-hint" style={{ marginTop: 16 }}>
            Saldo inicial de {formatBRL(account.initial_balance)} não muda aqui: alterar o saldo
            inicial mudaria o saldo de todo o histórico.
          </p>

          {error && <p className="accounts-alert" role="alert">{error}</p>}

          <div className="modal-actions">
            <button type="button" className="button-secondary" onClick={onClose}>Cancelar</button>
            <button type="submit" className="button-primary" disabled={saving}>
              {saving ? "Salvando…" : "Salvar alterações"}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
