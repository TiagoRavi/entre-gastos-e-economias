import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import type { BudgetSummary } from "../../budgets/hooks/useBudgets"
import { api } from "../../../api/client"
import { formatBRL, isNegative, withoutSign } from "../../../shared/utils/money"
import { monthName } from "../../../shared/utils/months"

interface Props {
  // null = mês atual (a API escolhe)
  month: string | null
  // Explica por que é esse mês (ex.: "último mês do intervalo")
  note?: string
}

// Resumo dos orçamentos do mês; números e situação vêm da API.
export default function BudgetSnapshotCard({ month, note }: Props) {
  const [summary, setSummary] = useState<BudgetSummary | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let ignore = false
    api
      .get("/budgets/summary", { params: month ? { month } : undefined })
      .then((res) => {
        if (ignore) return
        setSummary(res.data)
        setFailed(false)
      })
      .catch((error) => {
        if (ignore) return
        console.error("Erro ao carregar orçamentos", error)
        setFailed(true)
      })
    return () => {
      ignore = true
    }
  }, [month])

  const attention = summary?.items.filter((i) => i.status === "attention").length ?? 0
  const exceeded = summary?.items.filter((i) => i.status === "exceeded").length ?? 0
  const savings = summary?.totals.savings ?? null

  return (
    <section className="card budget-snapshot" aria-label="Orçamentos do mês">
      <header className="breakdown-header">
        <div>
          <h3>Orçamentos</h3>
          <p className="dash-hint">
            {summary ? monthName(summary.month) : " "}
            {summary && note ? ` · ${note}` : ""}
          </p>
        </div>
        <Link to="/budgets" className="dash-link">Ver orçamentos →</Link>
      </header>

      {failed && <p className="dash-hint">Não foi possível carregar os orçamentos.</p>}

      {summary && summary.items.length === 0 && (
        <p className="dash-hint">Nenhum orçamento nesse mês.</p>
      )}

      {summary && summary.items.length > 0 && (
        <>
          <dl className="snapshot-values">
            <div>
              <dt>Orçado</dt>
              <dd>{formatBRL(summary.totals.monthly_limit)}</dd>
            </div>
            <div>
              <dt>Gasto</dt>
              <dd>{formatBRL(summary.totals.spent)}</dd>
            </div>
            {savings !== null ? (
              <div>
                <dt>{isNegative(savings) ? "Estourou no mês" : "Economia do mês"}</dt>
                <dd className={isNegative(savings) ? "text-negative" : "text-income"}>
                  {formatBRL(withoutSign(savings))}
                </dd>
              </div>
            ) : (
              <div>
                <dt>{isNegative(summary.totals.remaining) ? "Acima do orçado" : "Restante"}</dt>
                <dd className={isNegative(summary.totals.remaining) ? "text-negative" : undefined}>
                  {formatBRL(withoutSign(summary.totals.remaining))}
                </dd>
              </div>
            )}
          </dl>

          <div className="snapshot-status">
            {exceeded > 0 && (
              <span className="snapshot-badge is-exceeded">
                <span aria-hidden="true">✕</span> {exceeded} {exceeded === 1 ? "estourou" : "estouraram"}
              </span>
            )}
            {attention > 0 && (
              <span className="snapshot-badge is-attention">
                <span aria-hidden="true">!</span> {attention} em atenção
              </span>
            )}
            {exceeded === 0 && attention === 0 && (
              <span className="snapshot-badge is-ok">
                <span aria-hidden="true">✓</span> Todos dentro do limite
              </span>
            )}
          </div>
        </>
      )}
    </section>
  )
}
