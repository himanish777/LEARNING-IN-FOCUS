import { createContext, useContext, useState, useCallback } from 'react'
import api from '../api/client'

const AdminAuthContext = createContext(null)

export function AdminAuthProvider({ children }) {
  const [adminToken, setAdminToken] = useState(
    () => localStorage.getItem('rtrp_admin_token')
  )

  const adminLogin = useCallback(async (username, password) => {
    const res = await api.post('/admin/login', { username, password })
    const { access_token } = res.data
    localStorage.setItem('rtrp_admin_token', access_token)
    setAdminToken(access_token)
    return access_token
  }, [])

  const adminLogout = useCallback(() => {
    localStorage.removeItem('rtrp_admin_token')
    setAdminToken(null)
  }, [])

  return (
    <AdminAuthContext.Provider value={{ adminToken, adminLogin, adminLogout }}>
      {children}
    </AdminAuthContext.Provider>
  )
}

export function useAdminAuth() {
  return useContext(AdminAuthContext)
}
