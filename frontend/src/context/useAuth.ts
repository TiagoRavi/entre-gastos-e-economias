import { createContext, useContext } from "react"

// Contexto e hook de autenticação. Ficam fora de AuthContext.tsx para que
// aquele arquivo exporte só o componente AuthProvider (Fast Refresh do Vite).

export interface User {
  id: number
  email: string
  name?: string
}

export interface AuthContextType {
  token: string | null
  user: User | null
  loading: boolean
  isAuthenticated: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const useAuth = () => {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error("useAuth must be used within AuthProvider")
  }

  return context
}
