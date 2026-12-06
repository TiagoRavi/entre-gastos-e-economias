import type { ReactNode } from "react"
import { Link } from "react-router-dom"

interface Props {
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}

// Moldura comum das telas de login e cadastro.
export default function AuthCard({ title, subtitle, children, footer }: Props) {
  return (
    <main className="auth-page">
      <div className="auth-card">
        <Link to="/" className="auth-brand">
          <span className="auth-brand-badge" aria-hidden="true">💰</span>
          Finance
        </Link>

        <h1 className="auth-title">{title}</h1>
        <p className="auth-subtitle">{subtitle}</p>

        {children}

        <p className="auth-footer">{footer}</p>
      </div>
    </main>
  )
}
