import Card from "../../../shared/components/ui/Card"
import type { SummaryData } from "../types/dashboard.types"

interface DashboardSummaryCardsProps {
  balance: SummaryData | null
  currencyFormatter: Intl.NumberFormat
}

export default function DashboardSummaryCards({
  balance,
  currencyFormatter,
}: DashboardSummaryCardsProps) {
  // A API manda Decimal como string: converter antes de comparar/formatar.
  const income = Number(balance?.income ?? 0)
  const expense = Number(balance?.expense ?? 0)
  const result = Number(balance?.result ?? 0)

  return (
    <div style={gridStyle}>
      <Card
        title="Receitas"
        value={currencyFormatter.format(income)}
        subtitle="Entradas no período"
        color={GREEN}
        icon="📈"
      />

      <Card
        title="Despesas"
        value={currencyFormatter.format(expense)}
        subtitle="Saídas no período"
        color={RED}
        icon="📉"
      />

      <Card
        title="Resultado"
        value={currencyFormatter.format(result)}
        subtitle={result >= 0 ? "Saldo positivo" : "Saldo negativo"}
        color={result >= 0 ? BLUE : RED}
        icon={result >= 0 ? "💰" : "⚠️"}
      />
    </div>
  )
}

// O Card aceita "color" (cor do valor); antes era passado "accent", ignorado.
const GREEN = "#16a34a"
const RED = "#dc2626"
const BLUE = "#2563eb"

const gridStyle = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
  gap: "20px",
  marginBottom: "40px",
}