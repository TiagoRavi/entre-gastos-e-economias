import { monthName, shiftMonth, shortMonth } from "../../../shared/utils/months"
import type { MonthRange, PeriodMode } from "../types/dashboard.types"

interface Props {
  mode: PeriodMode
  month: string | null
  range: MonthRange | null
  onModeChange: (mode: PeriodMode) => void
  onMonthChange: (month: string) => void
  onRangeChange: (range: MonthRange) => void
}

const MODES: { value: PeriodMode; label: string }[] = [
  { value: "month", label: "Mês" },
  { value: "range", label: "Intervalo" },
  { value: "all", label: "Desde o início" }
]

interface StepperProps {
  label: string
  value: string | null
  text: (key: string) => string
  onChange: (key: string) => void
  // Só impede escolher um intervalo invertido; quem valida é a API.
  canGoBack?: boolean
  canGoForward?: boolean
}

function MonthStepper({ label, value, text, onChange, canGoBack = true, canGoForward = true }: StepperProps) {
  return (
    <div className="month-nav" role="group" aria-label={label}>
      <button
        type="button"
        onClick={() => value && onChange(shiftMonth(value, -1))}
        disabled={!value || !canGoBack}
        aria-label={`${label}: mês anterior`}
      >
        ‹
      </button>
      <span aria-live="polite">{value ? text(value) : "…"}</span>
      <button
        type="button"
        onClick={() => value && onChange(shiftMonth(value, 1))}
        disabled={!value || !canGoForward}
        aria-label={`${label}: mês seguinte`}
      >
        ›
      </button>
    </div>
  )
}

// "Mês": um mês. "Intervalo": de um mês a outro, inclusive.
// "Desde o início": o acumulado que a API calcula.
export default function PeriodSelector({ mode, month, range, onModeChange, onMonthChange, onRangeChange }: Props) {
  return (
    <div className="period-selector">
      <div className="scope-switch" role="radiogroup" aria-label="Período">
        {MODES.map((m) => (
          <button
            key={m.value}
            type="button"
            role="radio"
            aria-checked={mode === m.value}
            className={mode === m.value ? "is-active" : ""}
            onClick={() => onModeChange(m.value)}
          >
            {m.label}
          </button>
        ))}
      </div>

      {mode === "month" && (
        <MonthStepper label="Mês" value={month} text={monthName} onChange={onMonthChange} />
      )}

      {mode === "range" && (
        <div className="range-picker">
          <span className="range-label">De</span>
          <MonthStepper
            label="Mês inicial"
            value={range?.start ?? null}
            text={shortMonth}
            canGoForward={!!range && range.start < range.end}
            onChange={(start) => range && onRangeChange({ ...range, start })}
          />
          <span className="range-label">até</span>
          <MonthStepper
            label="Mês final"
            value={range?.end ?? null}
            text={shortMonth}
            canGoBack={!!range && range.start < range.end}
            onChange={(end) => range && onRangeChange({ ...range, end })}
          />
        </div>
      )}
    </div>
  )
}
