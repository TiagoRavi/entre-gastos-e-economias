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

// "1.234,56" → "1234.56"; "1234,5" → "1234.5"; "1.234" (milhar) → "1234".
// Só conversão de texto (sem float). Devolve null se não for um número
// com até 2 casas decimais; quem valida a regra (zero, limite) é a API.
export function parseBRLInput(text: string, allowNegative = false): DecimalString | null {
  let s = text.trim().replace(/^R\$\s*/, "").replace(/\s/g, "")
  // "-1.234,56" (ex.: saldo inicial de cartão): trata o sinal à parte
  if (allowNegative && /^-/.test(s)) {
    const rest = parseBRLInput(s.slice(1))
    return rest === null ? null : `-${rest}`
  }
  if (!s) return null

  if (s.includes(",")) {
    s = s.replace(/\./g, "").replace(",", ".")      // vírgula = decimal
  } else if (/^\d{1,3}(\.\d{3})+$/.test(s)) {
    s = s.replace(/\./g, "")                         // "1.234" = milhar
  }

  return /^\d+(\.\d{1,2})?$/.test(s) ? s : null
}

const decimalBR = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2
})

// "-1234.5" → "1.234,50" (para preencher o campo ao editar)
export function toBRLInput(value: DecimalString): string {
  return decimalBR.format(withoutSign(value) as unknown as number)
}
