import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import { useAdminAuth } from './context/AdminAuthContext'
import Layout from './components/Layout'
import PrivateRoute from './components/PrivateRoute'
import AdminRoute from './components/AdminRoute'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import Processing from './pages/Processing'
import Results from './pages/Results'
import AdminLogin from './pages/AdminLogin'
import AdminDashboard from './pages/AdminDashboard'

export default function App() {
  const { token } = useAuth()

  return (
    <Routes>
      {/* ── Teacher auth ── */}
      <Route path="/login" element={token ? <Navigate to="/dashboard" replace /> : <Login />} />

      {/* ── Admin ── */}
      <Route path="/admin/login"     element={<AdminLogin />} />
      <Route path="/admin/dashboard" element={<AdminRoute><AdminDashboard /></AdminRoute>} />

      {/* ── Protected teacher routes ── */}
      <Route element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard"            element={<Dashboard />} />
        <Route path="/upload"               element={<Upload />} />
        <Route path="/processing/:videoId"  element={<Processing />} />
        <Route path="/results/:videoId"     element={<Results />} />
      </Route>

      {/* ── Fallback ── */}
      <Route path="*" element={<Navigate to={token ? '/dashboard' : '/login'} replace />} />
    </Routes>
  )
}

