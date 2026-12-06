import { useEffect, useRef, useState } from "react"
import { Link, useLocation } from "react-router-dom"
import { useAuth } from "../../../context/useAuth"
import { useEscapeKey } from "../../hooks/useEscapeKey"
import { activeNavItem } from "./navItems"

function getInitials(name?: string) {
  if (!name) return "U"

  const parts = name.trim().split(" ").filter(Boolean)

  if (parts.length === 1) {
    return parts[0][0].toUpperCase()
  }

  return (parts[0][0] + parts[1][0]).toUpperCase()
}

interface TopbarProps {
  // Presentes só no painel (com barra lateral); sem eles a barra ocupa a
  // largura toda, como na landing.
  menuOpen?: boolean
  onMenuClick?: () => void
}

// Visual em shared/styles/navigation.css; posição em layout.css.
export default function Topbar({ menuOpen = false, onMenuClick }: TopbarProps) {
  const { user, logout, isAuthenticated } = useAuth()
  const { pathname } = useLocation()
  // O menu fica aberto só na página em que foi aberto: navegar fecha.
  const [openAt, setOpenAt] = useState<string | null>(null)
  const open = openAt === pathname
  const menuRef = useRef<HTMLDivElement>(null)

  useEscapeKey(() => setOpenAt(null))

  // Clique fora fecha
  useEffect(() => {
    if (!open) return
    const onPointerDown = (e: PointerEvent) => {
      if (!menuRef.current?.contains(e.target as Node)) setOpenAt(null)
    }
    document.addEventListener("pointerdown", onPointerDown)
    return () => document.removeEventListener("pointerdown", onPointerDown)
  }, [open])

  const inPanel = Boolean(onMenuClick)
  const pageTitle = inPanel ? activeNavItem(pathname)?.label : undefined
  const initials = getInitials(user?.name || user?.email)

  return (
    <header className={`app-topbar nav-topbar${inPanel ? "" : " app-topbar--full"}`}>
      {onMenuClick && (
        <button
          type="button"
          className="menu-toggle"
          onClick={onMenuClick}
          aria-label={menuOpen ? "Fechar menu" : "Abrir menu"}
          aria-expanded={menuOpen}
        >
          {menuOpen ? "✕" : "☰"}
        </button>
      )}

      {inPanel ? (
        <span className="topbar-title">{pageTitle}</span>
      ) : (
        <Link to="/" className="topbar-title topbar-home">Finance</Link>
      )}

      {!isAuthenticated && (
        <div className="topbar-auth">
          <Link to="/login" className="topbar-btn">Login</Link>
          <Link to="/register" className="topbar-btn is-primary">Criar conta</Link>
        </div>
      )}

      {isAuthenticated && (
        <div className="topbar-user" ref={menuRef}>
          <button
            type="button"
            className="topbar-profile"
            onClick={() => setOpenAt(open ? null : pathname)}
            aria-label="Menu do usuário"
            aria-haspopup="menu"
            aria-expanded={open}
          >
            <span className="topbar-avatar" aria-hidden="true">{initials}</span>
            <span className="topbar-user-info">
              <span className="topbar-user-name">{user?.name || "Usuário"}</span>
              <span className="topbar-user-email">{user?.email}</span>
            </span>
            <span className="topbar-chevron" aria-hidden="true">{open ? "▴" : "▾"}</span>
          </button>

          {open && (
            <div className="topbar-dropdown" role="menu" aria-label="Conta">
              <div className="topbar-dropdown-header">
                <span className="topbar-avatar is-large" aria-hidden="true">{initials}</span>
                <span className="topbar-user-info">
                  <strong className="topbar-user-name">{user?.name || "Usuário"}</strong>
                  <span className="topbar-user-email">{user?.email}</span>
                </span>
              </div>

              {/* Páginas ainda não existem */}
              <button type="button" role="menuitem" className="topbar-menu-item" disabled>
                <span aria-hidden="true">👤</span> Meu perfil
                <span className="topbar-soon">em breve</span>
              </button>
              <button type="button" role="menuitem" className="topbar-menu-item" disabled>
                <span aria-hidden="true">⚙️</span> Configurações
                <span className="topbar-soon">em breve</span>
              </button>

              <button type="button" role="menuitem" className="topbar-menu-item is-danger" onClick={logout}>
                <span aria-hidden="true">🚪</span> Sair
              </button>
            </div>
          )}
        </div>
      )}
    </header>
  )
}
