import * as React from 'react'
import {
  authApi,
  handleAuthError,
  type LoginPayload,
  type RegisterPayload,
  type UserRead,
} from '../api/auth'
import { setToken } from '../api/client'

export interface AuthContextType {
  user: UserRead | null
  loading: boolean
  isAuthenticated: boolean
  login: (payload: LoginPayload) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

const AuthContext = React.createContext<AuthContextType | undefined>(undefined)

export function useAuth() {
  const context = React.useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = React.useState<UserRead | null>(null)
  const [loading, setLoading] = React.useState(true)

  const refreshUser = React.useCallback(async () => {
    try {
      const data = await authApi.me()
      setUser(data)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = React.useCallback(
    async (payload: LoginPayload) => {
      try {
        const data = await authApi.login(payload)
        setToken(data.access_token)
        await refreshUser()
      } catch (error) {
        throw handleAuthError(error)
      }
    },
    [refreshUser]
  )

  const register = React.useCallback(
    async (payload: RegisterPayload) => {
      try {
        const data = await authApi.register(payload)
        setToken(data.access_token)
        await refreshUser()
      } catch (error) {
        throw handleAuthError(error)
      }
    },
    [refreshUser]
  )

  const logout = React.useCallback(async () => {
    try {
      await authApi.logout()
    } catch {
      // Ignore logout errors - clear local state regardless
    }
    setToken(null)
    setUser(null)
    setLoading(false)
  }, [])

  const value: AuthContextType = {
    user,
    loading,
    isAuthenticated: !!user,
    login,
    register,
    logout,
    refreshUser,
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}
