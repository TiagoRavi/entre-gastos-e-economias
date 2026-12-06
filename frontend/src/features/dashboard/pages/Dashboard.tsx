import AccountsDashboardCard from "../components/AccountsDashboardCard"
import BudgetSnapshotCard from "../components/BudgetSnapshotCard"
import CategoryBreakdownCard from "../components/CategoryBreakdownCard"
import PeriodSelector from "../components/PeriodSelector"
import { monthName } from "../../../shared/utils/months"
import SummaryTiles from "../components/SummaryTiles"
import { useDashboard } from "../hooks/useDashboard"
import { useAccounts } from "../../accounts/hooks/useAccounts"
import MonthlyMovementChart, {
  EXPENSE_COLOR,
  INCOME_COLOR
} from "../../../shared/components/charts/MonthlyMovementChart"
import "../dashboard.css"

export default function Dashboard() {
  const { month, setMonth, scope, setScope, loading, error, balance, expenses, incomes } = useDashboard()
  const { accounts, totalBalance, loading: loadingAccounts } = useAccounts()

  const allTime = scope === "accumulated"
  const periodLabel = allTime ? "Desde o início" : month ? `Em ${monthName(month)}` : ""

  return (
    <div className="dashboard-page">
      <header className="dash-header">
        <div>
          <h1 style={{ margin: 0 }}>Dashboard</h1>
          <p className="dash-hint" style={{ fontSize: 14 }}>
            Só transações confirmadas; transferências entre contas não contam.
          </p>
        </div>
        <PeriodSelector month={month} scope={scope} onMonthChange={setMonth} onScopeChange={setScope} />
      </header>

      {error && <p className="dash-alert" role="alert">Não foi possível carregar os indicadores.</p>}
      {loading && <p className="dash-hint">Carregando…</p>}

      <SummaryTiles balance={balance} accountsTotal={totalBalance} periodLabel={periodLabel} />

      {/* No modo "Desde o início" o gráfico termina no mês atual */}
      <MonthlyMovementChart endMonth={allTime ? undefined : month ?? undefined} />

      <div className="dash-grid">
        <CategoryBreakdownCard
          title="Para onde foi o dinheiro"
          subtitle={`Despesas por categoria · ${periodLabel}`}
          data={expenses}
          color={EXPENSE_COLOR}
          emptyText="Nenhuma despesa confirmada nesse período."
        />
        <CategoryBreakdownCard
          title="De onde veio"
          subtitle={`Receitas por categoria · ${periodLabel}`}
          data={incomes}
          color={INCOME_COLOR}
          emptyText="Nenhuma receita confirmada nesse período."
        />
        {/* Orçamento é sempre de um mês: em "Desde o início", o mês atual */}
        <BudgetSnapshotCard month={allTime ? null : month} />
        <AccountsDashboardCard accounts={accounts} totalBalance={totalBalance} loading={loadingAccounts} />
      </div>
    </div>
  )
}
