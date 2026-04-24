import { createContext, useContext, useState, useCallback } from 'react'
import api from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken]   = useState(() => localStorage.getItem('rtrp_token'))
  const [user,  setUser]    = useState(() => {
    try { return JSON.parse(localStorage.getItem('rtrp_user')) } catch { return null }
  })

  const login = useCallback(async (email, password) => {
    const res = await api.post('/login', { email, password })
    const { access_token, teacher } = res.data
    localStorage.setItem('rtrp_token', access_token)
    localStorage.setItem('rtrp_user', JSON.stringify(teacher))
    setToken(access_token)
    setUser(teacher)
    return teacher
  }, [])

  const logout = useCallback(async () => {
    try { await api.post('/logout') } catch { /* ignore */ }
    localStorage.removeItem('rtrp_token')
    localStorage.removeItem('rtrp_user')
    setToken(null)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ token, user, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
