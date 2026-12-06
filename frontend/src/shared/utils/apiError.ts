import axios from "axios"

// Mensagem de erro da API para mostrar ao usuário.
// 4xx com "detail" em texto: já vem em pt-BR do backend.
// 422 (validação do Pydantic): usa a mensagem do primeiro campo recusado.
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) return fallback

  const detail = error.response?.data?.detail
  if (typeof detail === "string") return detail

  if (error.response?.status === 422) {
    const msg = Array.isArray(detail) ? detail[0]?.msg : undefined
    return typeof msg === "string"
      ? msg.replace(/^Value error, /, "")
      : "Verifique os valores informados."
  }

  return fallback
}
