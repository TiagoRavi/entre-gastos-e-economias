// Nomes e navegação de meses no formato "AAAA-MM" (só calendário).
const MONTH_NAMES = [
  "janeiro", "fevereiro", "março", "abril", "maio", "junho",
  "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
]

// "2026-12" → "dezembro de 2026"
export const monthName = (key: string) => {
  const [year, m] = key.split("-")
  return `${MONTH_NAMES[Number(m) - 1]} de ${year}`
}

// "2026-12", +1 → "2027-01"
export const shiftMonth = (key: string, delta: number) => {
  const [year, m] = key.split("-").map(Number)
  const d = new Date(year, m - 1 + delta, 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`
}

const SHORT_NAMES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

// "2026-12" → "dez/26"
export const shortMonth = (key: string) => {
  const [year, m] = key.split("-")
  return `${SHORT_NAMES[Number(m) - 1]}/${year.slice(2)}`
}

// Meses de start a end, inclusive ("2026-10", "2026-12" → 3 meses)
export const monthsBetween = (start: string, end: string) => {
  const months: string[] = []
  for (let key = start; key <= end; key = shiftMonth(key, 1)) months.push(key)
  return months
}
