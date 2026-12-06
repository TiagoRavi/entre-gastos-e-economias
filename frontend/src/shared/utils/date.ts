// "Hoje" e "mês atual" no relógio local do usuário.
// Não usar new Date().toISOString(): ele devolve UTC e, à noite no Brasil,
// já aponta para o dia (ou mês) seguinte.
const pad = (n: number) => String(n).padStart(2, "0")

export function todayLocal(): string {
  const d = new Date()
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function currentMonthLocal(): string {
  return todayLocal().slice(0, 7)
}
