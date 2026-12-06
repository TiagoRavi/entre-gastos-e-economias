import { useState } from "react"
import { Link, useLocation, useNavigate } from "react-router-dom"
import { useAuth } from "../../../context/useAuth"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import AuthCard from "../components/AuthCard"
import PasswordField from "../components/PasswordField"
import "../styles/auth.css"

// Vindo do cadastro (se o login automático falhou): e-mail já preenchido.
type LoginState = { email?: string; notice?: string } | null

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const state = useLocation().state as LoginState

  const [email, setEmail] = useState(state?.email ?? "")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login(email, password)
      navigate("/dashboard")
    } catch (err) {
      // Mensagem da API: senha errada, muitas tentativas…
      setError(apiErrorMessage(err, "Não foi possível entrar. Tente de novo."))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthCard
      title="Entrar"
      subtitle="Acesse seu painel financeiro."
      footer={<>Não tem conta? <Link to="/register">Criar conta</Link></>}
    >
      <form className="auth-form" onSubmit={handleSubmit}>
        {state?.notice && !error && <p className="auth-message is-info" role="status">{state.notice}</p>}
        {error && <p className="auth-message is-error" role="alert">{error}</p>}

        <div className="auth-field">
          <label htmlFor="login-email">E-mail</label>
          <input
            id="login-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </div>

        <PasswordField value={password} onChange={setPassword} autoComplete="current-password" />

        <button className="auth-button" type="submit" disabled={loading}>
          {loading ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </AuthCard>
  )
}
