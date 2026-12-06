import { useEffect, useState } from "react"
import { Outlet } from "react-router-dom"
import Sidebar from "../shared/components/navigation/Sidebar"
import Topbar from "../shared/components/navigation/Topbar"
import Footer from "../shared/components/navigation/Footer"
import FinanceAssistantButton from "../shared/components/assistant/FinanceAssistantButton"

// Posição e tamanhos (e a gaveta < 1024px) ficam em shared/styles/layout.css.
export default function DashboardLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const closeMenu = () => setMenuOpen(false)

  // Esc fecha a gaveta
  useEffect(() => {
    if (!menuOpen) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenuOpen(false)
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [menuOpen])

  return (
    <div>
      <Topbar menuOpen={menuOpen} onMenuClick={() => setMenuOpen((open) => !open)} />
      <Sidebar open={menuOpen} onNavigate={closeMenu} />

      <div
        className={`app-backdrop${menuOpen ? " is-open" : ""}`}
        onClick={closeMenu}
        aria-hidden="true"
      />

      <main className="app-main" style={mainStyle}>
        <div style={contentWrapper}>
          <div className="app-content">
            <Outlet />
          </div>

          <Footer />
        </div>
      </main>

      {/* 👇 BOTÃO DO ASSISTENTE */}
      <FinanceAssistantButton />
    </div>
  )
}

const mainStyle = {
  background: "linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%)"
}

const contentWrapper = {
  minHeight: "calc(100vh - var(--topbar-height))",
  display: "flex",
  flexDirection: "column" as const
}
