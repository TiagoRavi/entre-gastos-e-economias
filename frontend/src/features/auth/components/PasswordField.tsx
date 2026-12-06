import { useId, useState } from "react"

interface Props {
  value: string
  onChange: (value: string) => void
  autoComplete: "current-password" | "new-password"
  // Texto de ajuda; quem valida a senha é a API.
  hint?: string
}

export default function PasswordField({ value, onChange, autoComplete, hint }: Props) {
  const id = useId()
  const [visible, setVisible] = useState(false)

  return (
    <div className="auth-field">
      <label htmlFor={id}>Senha</label>
      <div className="auth-password">
        <input
          id={id}
          type={visible ? "text" : "password"}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          autoComplete={autoComplete}
          aria-describedby={hint ? `${id}-hint` : undefined}
          required
        />
        <button
          type="button"
          className="auth-toggle"
          onClick={() => setVisible((v) => !v)}
          aria-pressed={visible}
          aria-label={visible ? "Esconder senha" : "Mostrar senha"}
        >
          {visible ? "Esconder" : "Mostrar"}
        </button>
      </div>
      {hint && <span id={`${id}-hint`} className="auth-hint">{hint}</span>}
    </div>
  )
}
