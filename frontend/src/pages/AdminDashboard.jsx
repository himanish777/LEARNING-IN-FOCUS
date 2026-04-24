import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAdminAuth } from '../context/AdminAuthContext'
import toast from 'react-hot-toast'
import {
  Shield, LogOut, UserPlus, Trash2, Loader,
  Users, Eye, EyeOff, RefreshCw,
} from 'lucide-react'
import axios from 'axios'

// Admin API helper — uses its own token
function makeAdminApi(token) {
  return axios.create({
    baseURL: '/api/admin',
    headers: { Authorization: `Bearer ${token}` },
  })
}

const INITIAL_FORM = { name: '', email: '', password: '' }

export default function AdminDashboard() {
  const { adminToken, adminLogout } = useAdminAuth()
  const navigate = useNavigate()

  // Stable axios instance — created once per mount, not per call
  const apiRef = useRef(makeAdminApi(adminToken))

  const [teachers, setTeachers]   = useState([])
  const [loading,  setLoading]    = useState(true)
  const [creating, setCreating]   = useState(false)
  const [form,     setForm]       = useState(INITIAL_FORM)
  const [showPw,   setShowPw]     = useState(false)
  const [deleting, setDeleting]   = useState(null)   // teacher id being deleted

  const fetchTeachers = async () => {
    setLoading(true)
    try {
      const res = await apiRef.current.get('/teachers')
      setTeachers(res.data)
    } catch (err) {
      if (err.response?.status === 403 || err.response?.status === 401) {
        toast.error('Session expired — please log in again')
        adminLogout()
        navigate('/admin/login')
      } else {
        toast.error('Failed to load teachers')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchTeachers() }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    if (form.password.length < 6) {
      toast.error('Password must be at least 6 characters')
      return
    }
    setCreating(true)
    try {
      const res = await apiRef.current.post('/create-teacher', form)
      setTeachers(prev => [res.data, ...prev])
      setForm(INITIAL_FORM)
      toast.success(`Account created for ${res.data.name}`)
    } catch (err) {
      toast.error(err.response?.data?.detail ?? 'Could not create account')
    } finally {
      setCreating(false)
    }
  }

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete account for "${name}"? This cannot be undone.`)) return
    setDeleting(id)
    try {
      await apiRef.current.delete(`/teachers/${id}`)
      setTeachers(prev => prev.filter(t => t.id !== id))
      toast.success('Account deleted')
    } catch (err) {
      toast.error(err.response?.data?.detail ?? 'Delete failed')
    } finally {
      setDeleting(null)
    }
  }

  const handleLogout = () => {
    adminLogout()
    navigate('/admin/login')
  }

  return (
    <div className="min-h-screen bg-surface">
      {/* Top bar */}
      <header className="bg-surface-card border-b border-surface-border px-8 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-amber-500 flex items-center justify-center">
            <Shield size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-bold text-white leading-tight">Admin Dashboard</p>
            <p className="text-xs text-slate-400 leading-tight">RTRP Platform</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchTeachers}
            className="text-slate-400 hover:text-slate-200 transition-colors p-1.5 rounded-lg hover:bg-surface-border"
            title="Refresh"
          >
            <RefreshCw size={16} />
          </button>
          <button onClick={handleLogout} className="flex items-center gap-1.5 text-sm text-slate-400 hover:text-red-400 transition-colors">
            <LogOut size={15} />
            Sign out
          </button>
        </div>
      </header>

      <div className="max-w-5xl mx-auto px-8 py-8 space-y-8">
        {/* Stats */}
        <div className="card flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-primary-500/20 flex items-center justify-center">
            <Users size={22} className="text-primary-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-white">{teachers.length}</p>
            <p className="text-sm text-slate-400">Teacher Accounts</p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6 items-start">
          {/* Create teacher form */}
          <div className="lg:col-span-2 card">
            <div className="flex items-center gap-2 mb-5">
              <UserPlus size={18} className="text-amber-400" />
              <h2 className="text-base font-semibold text-white">Create Teacher Account</h2>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
                <input
                  type="text"
                  required
                  placeholder="Jane Smith"
                  className="input-field"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
                <input
                  type="email"
                  required
                  placeholder="teacher@school.edu"
                  className="input-field"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
                <div className="relative">
                  <input
                    type={showPw ? 'text' : 'password'}
                    required
                    minLength={6}
                    placeholder="Min 6 characters"
                    className="input-field pr-10"
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                  />
                  <button
                    type="button"
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                    onClick={() => setShowPw(!showPw)}
                  >
                    {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>
              <button
                type="submit"
                disabled={creating}
                className="w-full bg-amber-500 hover:bg-amber-600 text-white font-semibold py-2.5 rounded-lg transition-all disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {creating
                  ? <><Loader size={15} className="animate-spin" /> Creating…</>
                  : <><UserPlus size={15} /> Create Account</>
                }
              </button>
            </form>
          </div>

          {/* Teacher list */}
          <div className="lg:col-span-3 card overflow-hidden">
            <h2 className="text-base font-semibold text-white mb-4">Teacher Accounts</h2>
            {loading ? (
              <div className="flex items-center justify-center py-12 text-slate-400">
                <Loader size={24} className="animate-spin" />
              </div>
            ) : teachers.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 text-slate-500 gap-2">
                <Users size={30} />
                <p className="text-sm">No teacher accounts yet.</p>
              </div>
            ) : (
              <div className="divide-y divide-surface-border">
                {teachers.map(t => (
                  <div key={t.id} className="flex items-center justify-between py-3 gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-9 h-9 rounded-full bg-primary-500/20 flex items-center justify-center text-primary-400 text-sm font-bold shrink-0">
                        {t.name[0]?.toUpperCase()}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-slate-200 truncate">{t.name}</p>
                        <p className="text-xs text-slate-500 truncate">{t.email}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <p className="text-xs text-slate-500 hidden sm:block">
                        {new Date(t.created_at).toLocaleDateString()}
                      </p>
                      <button
                        onClick={() => handleDelete(t.id, t.name)}
                        disabled={deleting === t.id}
                        className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded-lg transition-all disabled:opacity-40"
                        title="Delete account"
                      >
                        {deleting === t.id
                          ? <Loader size={15} className="animate-spin" />
                          : <Trash2 size={15} />
                        }
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
