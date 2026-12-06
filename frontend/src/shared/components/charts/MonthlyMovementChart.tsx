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
import { dashboardService } from "../../../features/dashboard/services/dashboardService"
import type { CashflowItem } from "../../../features/dashboard/types/dashboard.types"
import { currentMonthLocal } from "../../utils/date"
import { formatBRL } from "../../utils/money"
import { monthsBetween, shiftMonth, shortMonth as monthLabel } from "../../utils/months"

// Cores validadas para daltonismo (ΔE 9,6 deutan/protan) e contraste ≥ 3:1
// sobre branco. Verde = entra, laranja = sai.
export const INCOME_COLOR = "#166534"
export const EXPENSE_COLOR = "#ea580c"
const MONTHS = 12

const brlCompact = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  notation: "compact",
  maximumFractionDigits: 1
})

type Row = {
  month: string
  // Texto da API: é o que aparece (tooltip, tabela)
  incomeText: string
  expenseText: string
  // Número só para o Recharts desenhar a altura da barra; nunca é exibido
  // nem usado em conta de dinheiro.
  income: number
  expense: number
}

// Os meses de `startMonth` a `endMonth`, com zero onde não houve movimento.
function monthRows(items: CashflowItem[], startMonth: string, endMonth: string): Row[] {
  const byMonth = new Map(items.map((item) => [item.month, item]))

  return monthsBetween(startMonth, endMonth).map((key) => {
    const item = byMonth.get(key)
    const incomeText = item?.income ?? "0.00"
    const expenseText = item?.expense ?? "0.00"
    return { month: key, incomeText, expenseText, income: Number(incomeText), expense: Number(expenseText) }
  })
}

interface Props {
  // Último mês mostrado (padrão: mês atual)
  endMonth?: string
  // Primeiro mês mostrado (padrão: 12 meses até endMonth)
  startMonth?: string
}

export default function MonthlyMovementChart({ endMonth, startMonth }: Props) {
  const [items, setItems] = useState<CashflowItem[]>([])
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    // "accumulated" traz todos os meses.
    dashboardService
      .getMonthlyCashflow()
      .then((data) => setItems(data.accumulated ?? []))
      .catch((error) => {
        console.error("Erro ao carregar movimentação mensal", error)
        setFailed(true)
      })
      .finally(() => setLoading(false))
  }, [])

  const last = endMonth ?? currentMonthLocal()
  const first = startMonth ?? shiftMonth(last, -(MONTHS - 1))
  const data = useMemo(() => monthRows(items, first, last), [items, first, last])
  const empty = data.every((d) => d.income === 0 && d.expense === 0)

  return (
    <div className="card">
      <h3 style={{ margin: 0 }}>Movimentação</h3>
      <p style={subtitle}>
        Entradas e saídas confirmadas por mês, sem transferências (
        {startMonth ? `${monthLabel(first)} a ${monthLabel(last)}` : `12 meses até ${monthLabel(last)}`})
      </p>

      {loading && <p style={message}>Carregando…</p>}
      {!loading && failed && <p style={message}>Não foi possível carregar a movimentação.</p>}
      {!loading && !failed && empty && <p style={message}>Nenhuma movimentação confirmada nesse período.</p>}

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
                  // Mostra o texto da API, não o número do desenho
                  formatter={(_value, _name, item) => {
                    const row = item.payload as Row
                    return formatBRL(item.dataKey === "income" ? row.incomeText : row.expenseText)
                  }}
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
          <table className="sr-only">
            <caption>Movimentação mensal</caption>
            <thead>
              <tr><th>Mês</th><th>Entradas</th><th>Saídas</th></tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.month}>
                  <td>{monthLabel(d.month)}</td>
                  <td>{formatBRL(d.incomeText)}</td>
                  <td>{formatBRL(d.expenseText)}</td>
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
