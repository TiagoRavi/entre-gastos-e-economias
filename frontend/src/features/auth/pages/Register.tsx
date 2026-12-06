import { useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { api } from "../../../api/client"
import { useAuth } from "../../../context/useAuth"
import { apiErrorMessage } from "../../../shared/utils/apiError"
import AuthCard from "../components/AuthCard"
import PasswordField from "../components/PasswordField"
import "../styles/auth.css"

export default function Register() {
  const { login } = useAuth()
  const navigate = useNavigate()

  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      await api.post("/auth/register", { name, email, password })
    } catch (err) {
      // Regras de senha, e-mail repetido, cadastro fechado: a API explica.
      setError(apiErrorMessage(err, "Não foi possível criar a conta. Tente de novo."))
      setLoading(false)
      return
    }

    // Conta criada: entra direto
    try {
      await login(email, password)
      navigate("/dashboard")
    } catch {
      navigate("/login", { state: { email, notice: "Conta criada. Entre com seu e-mail e senha." } })
    }
  }

  return (
    <AuthCard
      title="Criar conta"
      subtitle="Comece a organizar seus gastos e economias."
      footer={<>Já tem conta? <Link to="/login">Entrar</Link></>}
    >
      <form className="auth-form" onSubmit={handleSubmit}>
        {error && <p className="auth-message is-error" role="alert">{error}</p>}

        <div className="auth-field">
          <label htmlFor="register-name">Nome</label>
          <input
            id="register-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoComplete="name"
            maxLength={100}
            required
          />
        </div>

        <div className="auth-field">
          <label htmlFor="register-email">E-mail</label>
          <input
            id="register-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </div>

        <PasswordField
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
          hint="Mínimo de 10 caracteres."
        />

        <button className="auth-button" type="submit" disabled={loading}>
          {loading ? "Criando conta…" : "Criar conta"}
        </button>
      </form>
    </AuthCard>
  )
}
