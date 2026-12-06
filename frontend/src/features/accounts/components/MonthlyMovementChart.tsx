import { useEffect, useMemo, useState } from "react"
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts"
import { dashboardService } from "../../dashboard/services/dashboardService"
import { mapCashflow } from "../../dashboard/utils/dashboardMappers"
import type { Cashflow } from "../../dashboard/types/dashboard.types"
import { currentMonthLocal } from "../../../shared/utils/date"

// Cores validadas para daltonismo (ΔE 9,6 deutan/protan) e contraste ≥ 3:1
// sobre branco. Verde = entra, laranja = sai.
const INCOME_COLOR = "#166534"
const EXPENSE_COLOR = "#ea580c"
const MONTHS = 12

const MONTH_LABELS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" })
const brlCompact = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  notation: "compact",
  maximumFractionDigits: 1
})

// "2026-12" → "dez/26"
const monthLabel = (key: string) => {
  const [year, month] = key.split("-")
  return `${MONTH_LABELS[Number(month) - 1]}/${year.slice(2)}`
}

// Os últimos N meses até o atual, com zero onde não houve movimento.
function lastMonths(items: Cashflow[], count: number): Cashflow[] {
  const byMonth = new Map(items.map((item) => [item.month, item]))
  const [year, month] = currentMonthLocal().split("-").map(Number)

  return Array.from({ length: count }, (_, i) => {
    const date = new Date(year, month - 1 - (count - 1 - i), 1)
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`
    return byMonth.get(key) ?? { month: key, income: 0, expense: 0 }
  })
}

export default function MonthlyMovementChart() {
  const [items, setItems] = useState<Cashflow[]>([])
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    // Período vazio = a API devolve todos os meses em "accumulated".
    dashboardService
      .getMonthlyCashflow({})
      .then((data) => setItems(mapCashflow(data, "accumulated")))
      .catch((error) => {
        console.error("Erro ao carregar movimentação mensal", error)
        setFailed(true)
      })
      .finally(() => setLoading(false))
  }, [])

  const data = useMemo(() => lastMonths(items, MONTHS), [items])
  const empty = data.every((d) => d.income === 0 && d.expense === 0)

  return (
    <div className="card">
      <h3 style={{ margin: 0 }}>Movimentação</h3>
      <p style={subtitle}>
        Entradas e saídas confirmadas por mês, sem transferências (últimos {MONTHS} meses)
      </p>

      {loading && <p style={message}>Carregando…</p>}
      {!loading && failed && <p style={message}>Não foi possível carregar a movimentação.</p>}
      {!loading && !failed && empty && <p style={message}>Ainda não há movimentação confirmada.</p>}

      {!loading && !failed && !empty && (
        <>
          <div style={{ width: "100%", height: 260 }} aria-hidden="true">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data} barGap={2} barCategoryGap="20%" margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="#eef2f7" />
                <XAxis
                  dataKey="month"
                  tickFormatter={monthLabel}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                  interval="preserveStartEnd"
                />
                <YAxis
                  tickFormatter={(v: number) => brlCompact.format(v)}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                  width={72}
                />
                <Tooltip
                  cursor={{ fill: "rgba(100,116,139,0.08)" }}
                  formatter={(value) => brl.format(Number(value))}
                  labelFormatter={(label) => monthLabel(String(label))}
                />
                <Legend
                  iconType="square"
                  wrapperStyle={{ fontSize: 12 }}
                  formatter={(value) => <span style={{ color: "#334155" }}>{value}</span>}
                />
                <Bar dataKey="income" name="Entradas" fill={INCOME_COLOR} radius={[4, 4, 0, 0]} maxBarSize={18} />
                <Bar dataKey="expense" name="Saídas" fill={EXPENSE_COLOR} radius={[4, 4, 0, 0]} maxBarSize={18} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Mesmos dados em tabela, para leitores de tela */}
          <table style={srOnly}>
            <caption>Movimentação mensal</caption>
            <thead>
              <tr><th>Mês</th><th>Entradas</th><th>Saídas</th></tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.month}>
                  <td>{monthLabel(d.month)}</td>
                  <td>{brl.format(d.income)}</td>
                  <td>{brl.format(d.expense)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  )
}

const subtitle = {
  margin: "4px 0 16px",
  fontSize: "13px",
  color: "#64748b"
}

const message = {
  fontSize: "14px",
  color: "#64748b"
}

const srOnly = {
  position: "absolute" as const,
  width: "1px",
  height: "1px",
  padding: 0,
  margin: "-1px",
  overflow: "hidden",
  clip: "rect(0, 0, 0, 0)",
  whiteSpace: "nowrap" as const,
  border: 0
}
