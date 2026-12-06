import { formatBRL, isNegative } from "../../../shared/utils/money"
import type { DecimalString } from "../../../shared/utils/money"
import type { SummaryData } from "../types/dashboard.types"

interface Props {
  balance: SummaryData | null
  accountsTotal: DecimalString | null
  periodLabel: string
}

// Valores prontos da API, formatados direto da string (sem float).
export default function SummaryTiles({ balance, accountsTotal, periodLabel }: Props) {
  const result = balance?.result ?? null
  const resultNegative = result !== null && isNegative(result)

  return (
    <section className="summary-tiles" aria-label="Resumo">
      <div className="card summary-tile">
        <span className="summary-label"><span aria-hidden="true">↑</span> Receitas</span>
        <strong className="text-income">{balance ? formatBRL(balance.income) : "—"}</strong>
        <span className="dash-hint">{periodLabel}</span>
      </div>

      <div className="card summary-tile">
        <span className="summary-label"><span aria-hidden="true">↓</span> Despesas</span>
        <strong className="text-expense">{balance ? formatBRL(balance.expense) : "—"}</strong>
        <span className="dash-hint">{periodLabel}</span>
      </div>

      <div className="card summary-tile">
        <span className="summary-label">Resultado</span>
        <strong className={resultNegative ? "text-negative" : undefined}>
          {result !== null ? formatBRL(result) : "—"}
        </strong>
        <span className="dash-hint">
          {result === null ? periodLabel : resultNegative ? "Gastou mais do que recebeu" : "Receitas menos despesas"}
        </span>
      </div>

      <div className="card summary-tile">
        <span className="summary-label">Saldo nas contas</span>
        <strong className={accountsTotal && isNegative(accountsTotal) ? "text-negative" : undefined}>
          {accountsTotal !== null ? formatBRL(accountsTotal) : "—"}
        </strong>
        <span className="dash-hint">Hoje, somando as contas ativas</span>
      </div>
    </section>
  )
}
