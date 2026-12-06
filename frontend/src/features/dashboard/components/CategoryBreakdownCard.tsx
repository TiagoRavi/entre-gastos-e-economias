import { formatBRL } from "../../../shared/utils/money"
import type { CategoryBreakdown } from "../types/dashboard.types"

interface Props {
  title: string
  subtitle: string
  data: CategoryBreakdown | null
  color: string
  emptyText: string
}

// Ranking por categoria: uma barra de uma cor só por item, largura = % do
// total (percentual e total vêm prontos da API).
export default function CategoryBreakdownCard({ title, subtitle, data, color, emptyText }: Props) {
  const items = data?.items ?? []

  return (
    <section className="card breakdown-card" aria-label={title}>
      <header className="breakdown-header">
        <div>
          <h3>{title}</h3>
          <p className="dash-hint">{subtitle}</p>
        </div>
        {data && items.length > 0 && <strong className="breakdown-total">{formatBRL(data.total)}</strong>}
      </header>

      {items.length === 0 && <p className="dash-hint">{emptyText}</p>}

      {items.length > 0 && (
        <>
          <ul className="breakdown-list" aria-hidden="true">
            {items.map((item) => (
              <li key={item.category_name}>
                <div className="breakdown-row">
                  <span className="breakdown-name">{item.category_name}</span>
                  <span className="breakdown-value">
                    {formatBRL(item.total)}
                    <span className="dash-hint"> {item.percentage.replace(".", ",")}%</span>
                  </span>
                </div>
                <div className="breakdown-track">
                  <div style={{ width: `${item.percentage}%`, background: color }} />
                </div>
              </li>
            ))}
          </ul>

          {/* Mesmos dados em tabela, para leitores de tela */}
          <table className="sr-only">
            <caption>{title}</caption>
            <thead>
              <tr><th>Categoria</th><th>Valor</th><th>Percentual</th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.category_name}>
                  <td>{item.category_name}</td>
                  <td>{formatBRL(item.total)}</td>
                  <td>{item.percentage.replace(".", ",")}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}
