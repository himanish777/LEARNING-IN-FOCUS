import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import { Video, CheckCircle, Clock, Loader, AlertTriangle, Upload } from 'lucide-react'
import clsx from 'clsx'

const statusBadge = {
  completed:  'badge-success',
  processing: 'badge-info',
  pending:    'badge-warning',
  failed:     'badge-error',
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/dashboard')
      .then(r => setData(r.data))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full text-slate-400">
        <Loader size={28} className="animate-spin" />
      </div>
    )
  }

  const stats = data?.stats ?? {}
  const recentVideos = data?.recent_videos ?? []
  const topBehaviors = data?.top_behaviors ?? {}

  const cards = [
    { label: 'Total Videos',     value: stats.total_videos      ?? 0, icon: Video,         color: 'text-primary-400' },
    { label: 'Completed',        value: stats.completed_videos   ?? 0, icon: CheckCircle,   color: 'text-emerald-400' },
    { label: 'Processing',       value: stats.processing_videos  ?? 0, icon: Loader,        color: 'text-blue-400' },
    { label: 'Total Frames',     value: stats.total_analyses     ?? 0, icon: Clock,         color: 'text-amber-400' },
  ]

  return (
    <div className="p-8 space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 text-sm mt-0.5">Overview of classroom analysis activity</p>
        </div>
        <button onClick={() => navigate('/upload')} className="btn-primary flex items-center gap-2">
          <Upload size={16} />
          Upload Video
        </button>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="stat-card">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">{label}</span>
              <Icon size={18} className={color} />
            </div>
            <p className="text-3xl font-bold text-white">{value.toLocaleString()}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Recent Videos */}
        <div className="card xl:col-span-2 overflow-hidden">
          <h2 className="text-base font-semibold text-white mb-4">Recent Videos</h2>
          {recentVideos.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-slate-500 gap-2">
              <Video size={32} />
              <p className="text-sm">No videos yet. Upload your first classroom recording.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-slate-500 border-b border-surface-border">
                    <th className="pb-3 pr-4 font-medium">Filename</th>
                    <th className="pb-3 pr-4 font-medium">Status</th>
                    <th className="pb-3 pr-4 font-medium">Uploaded</th>
                    <th className="pb-3 font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-border">
                  {recentVideos.map(v => (
                    <tr key={v.id} className="hover:bg-surface-border/30 transition-colors">
                      <td className="py-3 pr-4 text-slate-200 max-w-xs truncate">{v.original_filename}</td>
                      <td className="py-3 pr-4">
                        <span className={clsx('badge', statusBadge[v.status] ?? 'badge-muted')}>
                          {v.status}
                        </span>
                      </td>
                      <td className="py-3 pr-4 text-slate-400 whitespace-nowrap">
                        {new Date(v.upload_time).toLocaleDateString()}
                      </td>
                      <td className="py-3">
                        {v.status === 'completed' && (
                          <button
                            onClick={() => navigate(`/results/${v.id}`)}
                            className="text-xs text-primary-400 hover:text-primary-300 font-medium"
                          >
                            View Results
                          </button>
                        )}
                        {v.status === 'processing' && (
                          <button
                            onClick={() => navigate(`/processing/${v.id}`)}
                            className="text-xs text-blue-400 hover:text-blue-300 font-medium"
                          >
                            View Progress
                          </button>
                        )}
                        {v.status === 'pending' && (
                          <button
                            onClick={() => navigate(`/processing/${v.id}`)}
                            className="text-xs text-amber-400 hover:text-amber-300 font-medium"
                          >
                            Process
                          </button>
                        )}
                        {v.status === 'failed' && (
                          <span className="text-xs text-red-400 flex items-center gap-1">
                            <AlertTriangle size={12} /> Failed
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Top Behaviors */}
        <div className="card">
          <h2 className="text-base font-semibold text-white mb-4">Top Behaviors</h2>
          {Object.keys(topBehaviors).length === 0 ? (
            <p className="text-slate-500 text-sm">No data yet.</p>
          ) : (
            <div className="space-y-3">
              {Object.entries(topBehaviors)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 6)
                .map(([behavior, count]) => {
                  const total = Object.values(topBehaviors).reduce((a, b) => a + b, 0)
                  const pct = total ? Math.round((count / total) * 100) : 0
                  return (
                    <div key={behavior}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-slate-300">{behavior}</span>
                        <span className="text-slate-500">{pct}%</span>
                      </div>
                      <div className="h-1.5 bg-surface rounded-full overflow-hidden">
                        <div
                          className="h-full bg-primary-500 rounded-full transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
