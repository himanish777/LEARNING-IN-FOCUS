import { Navigate } from 'react-router-dom'
import { useAdminAuth } from '../context/AdminAuthContext'

export default function AdminRoute({ children }) {
  const { adminToken } = useAdminAuth()
  return adminToken ? children : <Navigate to="/admin/login" replace />
}
