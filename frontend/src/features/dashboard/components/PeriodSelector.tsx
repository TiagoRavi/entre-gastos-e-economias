import { monthName, shiftMonth } from "../../../shared/utils/months"
import type { Scope } from "../types/dashboard.types"

interface Props {
  month: string | null
  scope: Scope
  onMonthChange: (month: string) => void
  onScopeChange: (scope: Scope) => void
}

// "Mês" mostra um mês; "Desde o início" mostra o acumulado que a API calcula.
export default function PeriodSelector({ month, scope, onMonthChange, onScopeChange }: Props) {
  return (
    <div className="period-selector">
      <div className="scope-switch" role="radiogroup" aria-label="Período">
        <button
          type="button"
          role="radio"
          aria-checked={scope === "monthly"}
          className={scope === "monthly" ? "is-active" : ""}
          onClick={() => onScopeChange("monthly")}
        >
          Mês
        </button>
        <button
          type="button"
          role="radio"
          aria-checked={scope === "accumulated"}
          className={scope === "accumulated" ? "is-active" : ""}
          onClick={() => onScopeChange("accumulated")}
        >
          Desde o início
        </button>
      </div>

      {scope === "monthly" && (
        <div className="month-nav" role="group" aria-label="Mês">
          <button
            type="button"
            onClick={() => month && onMonthChange(shiftMonth(month, -1))}
            disabled={!month}
            aria-label="Mês anterior"
          >
            ‹
          </button>
          <span aria-live="polite">{month ? monthName(month) : "…"}</span>
          <button
            type="button"
            onClick={() => month && onMonthChange(shiftMonth(month, 1))}
            disabled={!month}
            aria-label="Mês seguinte"
          >
            ›
          </button>
        </div>
      )}
    </div>
  )
}
