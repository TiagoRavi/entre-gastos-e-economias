import { useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { todayLocal } from "../../../shared/utils/date"
import { parseBRLInput } from "../../../shared/utils/money"
import type { Account } from "../types"
import { useEscapeKey } from "../../../shared/hooks/useEscapeKey"

interface Props {
  accounts: Account[]
  onClose: () => void
  onSaved: () => void
}

export default function TransferFormModal({ accounts, onClose, onSaved }: Props) {
  const [fromId, setFromId] = useState("")
  const [toId, setToId] = useState("")
  const [amount, setAmount] = useState("")
  const [date, setDate] = useState(todayLocal())
  const [description, setDescription] = useState("")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEscapeKey(onClose)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fromId || !toId) {
      setError("Escolha a conta de origem e a de destino.")
      return
    }
    const value = parseBRLInput(amount)
    if (value === null) {
      setError("Informe o valor no formato 1.234,56.")
      return
    }

    setSaving(true)
    setError(null)
    try {
      // Contas iguais, valor e contas ativas são validados pela API.
      await api.post("/transfers/", {
        from_account_id: Number(fromId),
        to_account_id: Number(toId),
        amount: value,
        description: description.trim() || null,
        date
      })
      onSaved()
    } catch (err) {
      setError(apiErrorMessage(err, "Não foi possível fazer a transferência."))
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
        aria-labelledby="transfer-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <h2 id="transfer-modal-title">Transferência entre contas</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Fechar">✕</button>
        </div>

        <p className="tx-muted" style={{ margin: "-8px 0 16px" }}>
          Só move dinheiro entre suas contas: não conta como receita nem despesa.
        </p>

        <form onSubmit={submit} noValidate>
          <div className="modal-grid">
            <div className="form-group">
              <label htmlFor="tr-from">De</label>
              <select id="tr-from" value={fromId} onChange={(e) => setFromId(e.target.value)}>
                <option value="">Selecione…</option>
                {accounts.map((acc) => (
                  <option key={acc.id} value={acc.id}>{acc.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="tr-to">Para</label>
              <select id="tr-to" value={toId} onChange={(e) => setToId(e.target.value)}>
                <option value="">Selecione…</option>
                {accounts.map((acc) => (
                  <option key={acc.id} value={acc.id}>{acc.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="tr-amount">Valor (R$)</label>
              <input
                id="tr-amount"
                type="text"
                inputMode="decimal"
                placeholder="0,00"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="tr-date">Data</label>
              <input id="tr-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </div>

            <div className="form-group full">
              <label htmlFor="tr-description">Descrição</label>
              <input
                id="tr-description"
                placeholder="Ex.: Reserva para a poupança"
                maxLength={255}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
          </div>

          {error && <p className="tx-alert" role="alert">{error}</p>}

          <div className="modal-actions">
            <button type="button" className="button-secondary" onClick={onClose}>Cancelar</button>
            <button type="submit" className="button-primary" disabled={saving}>
              {saving ? "Transferindo…" : "Transferir"}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
