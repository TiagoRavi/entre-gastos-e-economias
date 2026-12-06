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
