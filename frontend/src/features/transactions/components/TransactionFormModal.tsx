import { useState } from "react"
import { api } from "../../../api/client"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import { todayLocal } from "../../../shared/utils/date"
import { parseBRLInput, toBRLInput } from "../../../shared/utils/money"
import type { Account, Category, Transaction, TransactionType } from "../types"
import { useEscapeKey } from "../../../shared/hooks/useEscapeKey"

interface Props {
  accounts: Account[]
  categories: Category[]
  // null = nova transação
  transaction: Transaction | null
  onClose: () => void
  onSaved: () => void
}

export default function TransactionFormModal({ accounts, categories, transaction, onClose, onSaved }: Props) {
  const editing = transaction !== null

  const [accountId, setAccountId] = useState(transaction ? String(transaction.account_id) : "")
  const [type, setType] = useState<TransactionType>(transaction?.type ?? "expense")
  const [categoryId, setCategoryId] = useState(transaction?.category_id ? String(transaction.category_id) : "")
  const [amount, setAmount] = useState(transaction ? toBRLInput(transaction.amount) : "")
  const [date, setDate] = useState(transaction?.date ?? todayLocal())
  const [description, setDescription] = useState(transaction?.description ?? "")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEscapeKey(onClose)

  // A API recusa categoria de outro tipo; a lista mostra só as do tipo escolhido.
  const typeCategories = categories.filter((c) => c.type === type)

  const changeType = (next: TransactionType) => {
    setType(next)
    const current = categories.find((c) => String(c.id) === categoryId)
    if (current && current.type !== next) setCategoryId("")
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!accountId) {
      setError("Escolha a conta.")
      return
    }
    const value = parseBRLInput(amount)
    if (value === null) {
      setError("Informe o valor no formato 1.234,56.")
      return
    }

    // Valor vai positivo e como texto: o backend aplica o sinal pelo tipo.
    const body = {
      account_id: Number(accountId),
      category_id: categoryId ? Number(categoryId) : null,
      type,
      amount: value,
      description: description.trim() || null,
      date
    }

    setSaving(true)
    setError(null)
    try {
      if (editing) {
        await api.put(`/transactions/${transaction.id}`, body)
      } else {
        await api.post("/transactions/", body)
      }
      onSaved()
    } catch (err) {
      setError(apiErrorMessage(err, "Não foi possível salvar a transação."))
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
        aria-labelledby="transaction-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <h2 id="transaction-modal-title">{editing ? "Editar transação" : "Nova transação"}</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Fechar">✕</button>
        </div>

        <form onSubmit={submit} noValidate>
          {/* Tipo primeiro: define as categorias disponíveis */}
          <div className="type-toggle" role="radiogroup" aria-label="Tipo">
            <button
              type="button"
              role="radio"
              aria-checked={type === "expense"}
              className={type === "expense" ? "is-active is-expense" : ""}
              onClick={() => changeType("expense")}
            >
              ↓ Despesa
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={type === "income"}
              className={type === "income" ? "is-active is-income" : ""}
              onClick={() => changeType("income")}
            >
              ↑ Receita
            </button>
          </div>

          <div className="modal-grid">
            <div className="form-group">
              <label htmlFor="tx-amount">Valor (R$)</label>
              <input
                id="tx-amount"
                type="text"
                inputMode="decimal"
                placeholder="0,00"
                autoFocus
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="tx-date">Data</label>
              <input id="tx-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </div>

            <div className="form-group">
              <label htmlFor="tx-account">Conta</label>
              <select id="tx-account" value={accountId} onChange={(e) => setAccountId(e.target.value)}>
                <option value="">Selecione…</option>
                {accounts.map((acc) => (
                  <option key={acc.id} value={acc.id}>{acc.name}</option>
                ))}
                {/* conta arquivada em que a transação já está */}
                {editing && !accounts.some((a) => a.id === transaction.account_id) && (
                  <option value={transaction.account_id}>Conta arquivada</option>
                )}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="tx-category">Categoria</label>
              <select id="tx-category" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                <option value="">Sem categoria</option>
                {typeCategories.map((cat) => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group full">
              <label htmlFor="tx-description">Descrição</label>
              <input
                id="tx-description"
                placeholder="Ex.: Aluguel de dezembro"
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
              {saving ? "Salvando…" : editing ? "Salvar alterações" : "Adicionar transação"}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
