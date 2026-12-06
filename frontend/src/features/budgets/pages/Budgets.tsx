import { useState } from "react"
import { useBudgets } from "../hooks/useBudgets"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import type { BudgetItem, BudgetStatus, MonthStatus } from "../hooks/useBudgets"
import { useCategories } from "../../categories/hooks/useCategories"
import { formatBRL, isNegative, withoutSign } from "../../../shared/utils/money"
import "../budgets.css"

const MONTH_NAMES = [
  "janeiro", "fevereiro", "março", "abril", "maio", "junho",
  "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
]

// "2026-12" → "dezembro de 2026"
const monthName = (key: string) => {
  const [year, m] = key.split("-")
  return `${MONTH_NAMES[Number(m) - 1]} de ${year}`
}

// Navegação do seletor: mês anterior/seguinte (só calendário).
const shiftMonth = (key: string, delta: number) => {
  const [year, m] = key.split("-").map(Number)
  const d = new Date(year, m - 1 + delta, 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`
}

// Como exibir cada situação que vem do backend: ícone + texto + cor,
// para não depender só da cor.
const STATUS_VIEW: Record<BudgetStatus, { label: string; icon: string; className: string }> = {
  ok: { label: "Dentro do limite", icon: "✓", className: "is-ok" },
  attention: { label: "Atenção", icon: "!", className: "is-attention" },
  exceeded: { label: "Estourou", icon: "✕", className: "is-exceeded" }
}

// Explica o que é a sobra em cada situação do mês (vinda da API).
const MONTH_NOTE: Record<MonthStatus, string> = {
  closed: "Mês fechado: o que sobrou de cada orçamento virou economia, já descontados os estouros.",
  open: "Mês em andamento: as sobras viram economia quando o mês fechar.",
  future: "Mês futuro: aqui fica só o planejado."
}

export default function Budgets() {
  const { summary, loadError, month, setMonth, createBudget, deleteBudget } = useBudgets()
  const { categories } = useCategories()

  const [categoryId, setCategoryId] = useState("")
  const [limit, setLimit] = useState("")
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  // O backend só aceita categoria de despesa; a lista mostra só essas
  // para não oferecer uma opção que ele vai recusar.
  const expenseCategories = categories.filter((c) => c.type === "expense")

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!categoryId || !limit) {
      setFormError("Escolha a categoria e informe o limite.")
      return
    }

    setSaving(true)
    setFormError(null)
    try {
      await createBudget(Number(categoryId), limit)
      setCategoryId("")
      setLimit("")
    } catch (error) {
      setFormError(apiErrorMessage(error, "Não foi possível criar o orçamento."))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (item: BudgetItem) => {
    if (!confirm(`Remover o orçamento de ${item.category_name}? As transações não são afetadas.`)) return
    setActionError(null)
    try {
      await deleteBudget(item.budget_id)
    } catch (error) {
      setActionError(apiErrorMessage(error, "Não foi possível remover o orçamento."))
    }
  }

  return (
    <div className="budgets-page">
      <header className="budgets-header">
        <div>
          <h1 style={{ margin: 0 }}>Orçamentos</h1>
          <p className="budgets-muted">Quanto você planeja gastar por categoria no mês.</p>
        </div>

        {month && (
          <div className="month-nav" role="group" aria-label="Mês do orçamento">
            <button type="button" onClick={() => setMonth(shiftMonth(month, -1))} aria-label="Mês anterior">‹</button>
            <span aria-live="polite">{monthName(month)}</span>
            <button type="button" onClick={() => setMonth(shiftMonth(month, 1))} aria-label="Mês seguinte">›</button>
          </div>
        )}
      </header>

      {loadError && (
        <p className="budgets-alert" role="alert">Não foi possível carregar os orçamentos.</p>
      )}

      {summary && (
        <>
          {/* Totais do mês, calculados pelo backend */}
          <section className="budgets-totals" aria-label="Totais do mês">
            <div className="card total-card">
              <span>Orçado</span>
              <strong>{formatBRL(summary.totals.monthly_limit)}</strong>
            </div>
            <div className="card total-card">
              <span>Gasto</span>
              <strong>{formatBRL(summary.totals.spent)}</strong>
            </div>
            {summary.totals.savings !== null ? (
              <div className="card total-card">
                <span>{isNegative(summary.totals.savings) ? "Estourou no mês" : "Economia do mês"}</span>
                <strong className={isNegative(summary.totals.savings) ? "text-exceeded" : "text-saved"}>
                  {formatBRL(withoutSign(summary.totals.savings))}
                </strong>
              </div>
            ) : (
              <div className="card total-card">
                <span>{isNegative(summary.totals.remaining) ? "Acima do orçado" : "Restante"}</span>
                <strong className={isNegative(summary.totals.remaining) ? "text-exceeded" : undefined}>
                  {formatBRL(withoutSign(summary.totals.remaining))}
                </strong>
              </div>
            )}
          </section>

          {summary.items.length > 0 && (
            <p className="budgets-muted" style={{ margin: "-8px 0 0" }}>
              {MONTH_NOTE[summary.month_status]}
            </p>
          )}

          <div className="budgets-layout">
            <section className="budgets-list" aria-label="Orçamentos do mês">
              {actionError && <p className="budgets-alert" role="alert">{actionError}</p>}

              {summary.items.length === 0 && (
                <div className="card budgets-empty">
                  <strong>Nenhum orçamento em {monthName(summary.month)}.</strong>
                  <span className="budgets-muted">Defina um limite para uma categoria no formulário.</span>
                </div>
              )}

              {summary.items.map((item) => {
                const view = STATUS_VIEW[item.status]
                return (
                  <article key={item.budget_id} className={`card budget-card ${view.className}`}>
                    <div className="budget-card-top">
                      <h3>{item.category_name}</h3>
                      <span className="status-badge">
                        <span aria-hidden="true">{view.icon}</span> {view.label}
                      </span>
                    </div>

                    <p className="budget-amounts">
                      <strong>{formatBRL(item.spent)}</strong>
                      <span className="budgets-muted"> de {formatBRL(item.monthly_limit)}</span>
                    </p>

                    <div
                      className="budget-bar"
                      role="progressbar"
                      aria-label={`Uso do orçamento de ${item.category_name}`}
                      aria-valuetext={`${item.percentage}% usado`}
                    >
                      {/* largura vinda direto da string; acima de 100% a barra fica cheia */}
                      <div style={{ width: `min(${item.percentage}%, 100%)` }} />
                    </div>

                    <div className="budget-card-bottom">
                      <span>
                        {item.savings !== null && !isNegative(item.savings)
                          ? <>Economizou <strong className="text-saved">{formatBRL(item.savings)}</strong></>
                          : item.status === "exceeded"
                          ? <>Passou <strong className="text-exceeded">{formatBRL(withoutSign(item.remaining))}</strong> do limite</>
                          : <>Restam <strong>{formatBRL(item.remaining)}</strong></>}
                        <span className="budgets-muted"> · {item.percentage.replace(".", ",")}%</span>
                      </span>
                      <button type="button" className="link-danger" onClick={() => handleDelete(item)}>
                        Remover
                      </button>
                    </div>
                  </article>
                )
              })}
            </section>

            <aside className="card budget-form-card">
              <h3 style={{ marginTop: 0 }}>Novo orçamento</h3>
              <p className="budgets-muted" style={{ margin: "-8px 0 16px" }}>Para {monthName(summary.month)}</p>

              <form onSubmit={handleSubmit} className="budget-form" noValidate>
                <div className="form-group">
                  <label htmlFor="budget-category">Categoria de despesa</label>
                  <select
                    id="budget-category"
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                  >
                    <option value="">Selecione…</option>
                    {expenseCategories.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="budget-limit">Limite mensal (R$)</label>
                  <input
                    id="budget-limit"
                    type="number"
                    inputMode="decimal"
                    min="0.01"
                    step="0.01"
                    placeholder="0,00"
                    value={limit}
                    onChange={(e) => setLimit(e.target.value)}
                  />
                </div>

                {formError && <p className="budgets-alert" role="alert">{formError}</p>}

                <button type="submit" className="button-primary" disabled={saving}>
                  {saving ? "Salvando…" : "Criar orçamento"}
                </button>
              </form>
            </aside>
          </div>
        </>
      )}
    </div>
  )
}
