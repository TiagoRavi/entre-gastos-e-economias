// Páginas do menu principal (barra lateral e título da topbar).
export const NAV_ITEMS = [
  { label: "Dashboard", path: "/dashboard", icon: "📊" },
  { label: "Contas", path: "/accounts", icon: "🏦" },
  { label: "Transações", path: "/transactions", icon: "💸" },
  { label: "Categorias", path: "/categories", icon: "🏷️" },
  { label: "Orçamentos", path: "/budgets", icon: "🎯" }
]

// Item da página atual, inclusive em subpáginas ("/accounts/3" → Contas)
export const activeNavItem = (pathname: string) =>
  NAV_ITEMS.find((item) => pathname === item.path || pathname.startsWith(`${item.path}/`))
