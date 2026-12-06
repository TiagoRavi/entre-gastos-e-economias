// Valores monetários chegam da API como string decimal ("1234.50") e nunca
// viram float: Intl.NumberFormat formata a string decimal de forma exata
// (ES2023). O tipo do TypeScript ainda pede number, daí o cast.
const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" })

export type DecimalString = string

export function formatBRL(value: DecimalString): string {
  return brl.format(value as unknown as number)
}

// Só para exibir "acima do limite em R$ X": tira o sinal da string.
export function withoutSign(value: DecimalString): DecimalString {
  return value.replace(/^-/, "")
}

export function isNegative(value: DecimalString): boolean {
  return value.trim().startsWith("-")
}
