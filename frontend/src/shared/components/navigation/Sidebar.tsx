import { Link, useLocation } from "react-router-dom"
import { NAV_ITEMS, activeNavItem } from "./navItems"

interface SidebarProps {
  // Só tem efeito abaixo de 1024px, onde a barra é uma gaveta (layout.css)
  open?: boolean
  onNavigate?: () => void
}

// Visual em shared/styles/navigation.css; posição em layout.css.
export default function Sidebar({ open = false, onNavigate }: SidebarProps) {
  const active = activeNavItem(useLocation().pathname)

  return (
    <aside className={`app-sidebar nav-sidebar${open ? " is-open" : ""}`}>
      <Link to="/dashboard" className="nav-brand" onClick={onNavigate}>
        <span className="nav-brand-badge" aria-hidden="true">💰</span>
        <span>
          <span className="nav-brand-title">Finance</span>
          <span className="nav-brand-subtitle">Painel financeiro</span>
        </span>
      </Link>

      <nav aria-label="Menu principal">
        <ul className="nav-list">
          {NAV_ITEMS.map((item) => {
            const isActive = item === active
            return (
              <li key={item.path}>
                <Link
                  to={item.path}
                  onClick={onNavigate}
                  aria-current={isActive ? "page" : undefined}
                  className={`nav-link${isActive ? " is-active" : ""}`}
                >
                  <span className="nav-icon" aria-hidden="true">{item.icon}</span>
                  {item.label}
                </Link>
              </li>
            )
          })}
        </ul>
      </nav>
    </aside>
  )
}
