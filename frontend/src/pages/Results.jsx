import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../api/client'
import {
  PieChart, Pie, Cell, Tooltip, Legend,
  AreaChart, Area, XAxis, YAxis, CartesianGrid, ResponsiveContainer,
} from 'recharts'
import {
  Loader, ArrowLeft, TrendingUp, Users, Clock, Brain,
  CheckCircle, AlertTriangle, User, Moon, Video, Download,
} from 'lucide-react'

const BEHAVIOR_COLORS = {
  'Attentive':  '#22c55e',
  'Distracted': '#f59e0b',
  'Sleeping':   '#94a3b8',
}

const PieTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const { name, value } = payload[0]
  return (
    <div className="bg-surface-card border border-surface-border rounded-lg px-3 py-2 text-xs text-slate-200">
      <p className="font-semibold">{name}</p>
      <p className="text-slate-400">{value} seconds</p>
    </div>
  )
}

const AreaTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  const pct = Math.round(payload[0].value * 100)
  return (
    <div className="bg-surface-card border border-surface-border rounded-lg px-3 py-2 text-xs">
      <p className="text-slate-400 mb-1">At {label}s</p>
      <p className={`font-bold ${pct >= 60 ? 'text-emerald-400' : pct >= 35 ? 'text-amber-400' : 'text-red-400'}`}>
        {pct}% attentive
      </p>
    </div>
  )
}

function StudentCard({ student }) {
  const pct      = student.attention_pct
  const color    = pct >= 70 ? 'text-emerald-400' : pct >= 45 ? 'text-amber-400' : 'text-red-400'
  const barColor = pct >= 70 ? 'bg-emerald-400'   : pct >= 45 ? 'bg-amber-400'   : 'bg-red-400'
  const badgeCls = student.dominant_behavior === 'Attentive'
    ? 'bg-emerald-500/20 text-emerald-300'
    : student.dominant_behavior === 'Sleeping'
      ? 'bg-slate-500/20 text-slate-300'
      : 'bg-amber-500/20 text-amber-300'

  return (
    <div className="card flex flex-col items-center text-center p-4 gap-2">
      {/* Photo */}
      <div className="w-20 h-20 rounded-full overflow-hidden border-2 border-surface-border flex-shrink-0 bg-surface flex items-center justify-center">
        {student.photo_url ? (
          <img
            src={student.photo_url}
            alt={`Student ${student.track_id}`}
            className="w-full h-full object-cover"
          />
        ) : (
          <User size={32} className="text-slate-500" />
        )}
      </div>

      {/* ID + badge */}
      <div>
        <p className="font-semibold text-white text-sm">Student #{student.track_id}</p>
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium mt-1 inline-block ${badgeCls}`}>
          {student.dominant_behavior}
        </span>
      </div>

      {/* Attention bar */}
      <div className="w-full">
        <div className="flex justify-between text-xs mb-1">
          <span className="text-slate-400">Attention</span>
          <span className={`font-bold ${color}`}>{pct}%</span>
        </div>
        <div className="h-1.5 bg-surface-border rounded-full overflow-hidden">
          <div className={`h-full ${barColor} rounded-full`} style={{ width: `${pct}%` }} />
        </div>
      </div>

      {/* Mini stat grid */}
      <div className="w-full grid grid-cols-3 gap-1 text-xs">
        <div className="bg-surface rounded p-1.5">
          <p className="text-slate-400">Frames</p>
          <p className="font-semibold text-slate-200">{student.total_frames}</p>
        </div>
        <div className="bg-surface rounded p-1.5">
          <p className="text-slate-400">Distracts</p>
          <p className="font-semibold text-amber-400">{student.distraction_events}</p>
        </div>
        <div className="bg-surface rounded p-1.5">
          <p className="text-slate-400">Sleeping</p>
          <p className="font-semibold text-slate-400">{student.sleeping_frames}</p>
        </div>
      </div>
    </div>
  )
}

export default function Results() {
  const { videoId } = useParams()
  const navigate    = useNavigate()

  const [results,        setResults]        = useState(null)
  const [summary,        setSummary]        = useState(null)
  const [studentResults, setStudentResults] = useState([])
  const [loading,        setLoading]        = useState(true)
  const [error,          setError]          = useState(null)

  useEffect(() => {
    Promise.all([
      api.get(`/results/${videoId}`),
      api.get(`/engagement-summary/${videoId}`),
      api.get(`/student-results/${videoId}`),
    ])
      .then(([r, s, sr]) => {
        setResults(r.data)
        setSummary(s.data)
        setStudentResults(sr.data)
      })
      .catch(e => setError(e.response?.data?.detail ?? 'Failed to load results'))
      .finally(() => setLoading(false))
  }, [videoId])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader size={28} className="animate-spin text-primary-400" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-8 max-w-lg mx-auto">
        <div className="card border-red-500/30 bg-red-500/10 text-red-300">{error}</div>
      </div>
    )
  }

  const dist = summary.behavior_distribution
  const total = Object.values(dist).reduce((a, b) => a + b, 0) || 1
  const attentivePct  = Math.round(((dist['Attentive']  ?? 0) / total) * 100)
  const distractedPct = Math.round(((dist['Distracted'] ?? 0) / total) * 100)
  const sleepingPct   = Math.round(((dist['Sleeping']   ?? 0) / total) * 100)

  const pieData  = Object.entries(dist).map(([name, value]) => ({ name, value }))
  const lineData = summary.engagement_over_time.map(d => ({
    t: Math.round(d.timestamp),
    score: d.score,
  }))

  const scorePct   = Math.round(summary.overall_engagement_score * 100)
  const scoreColor = scorePct >= 70 ? 'text-emerald-400' : scorePct >= 45 ? 'text-amber-400' : 'text-red-400'
  const scoreLabel = scorePct >= 70 ? 'Good' : scorePct >= 45 ? 'Moderate' : 'Poor'

  return (
    <div className="p-8 space-y-8">
      {/* Header */}
      <div>
        <button
          onClick={() => navigate('/dashboard')}
          className="flex items-center gap-1.5 text-sm text-slate-400 hover:text-slate-200 mb-3 transition-colors"
        >
          <ArrowLeft size={16} /> Back to Dashboard
        </button>
        <h1 className="text-2xl font-bold text-white">Attention Analysis</h1>
        <p className="text-slate-400 text-sm mt-0.5 truncate max-w-sm">{results.filename}</p>
      </div>

      {/* Overall score banner */}
      <div className="card flex flex-col sm:flex-row items-center gap-6 py-6">
        <div className="text-center sm:text-left">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Overall Attention Score</p>
          <p className={`text-6xl font-black ${scoreColor}`}>{scorePct}%</p>
          <p className={`text-sm font-semibold mt-1 ${scoreColor}`}>{scoreLabel} class engagement</p>
        </div>
        <div className="flex-1 grid grid-cols-3 gap-4 w-full">
          {[
            { label: 'Attentive',          pct: attentivePct,  color: 'text-emerald-400', bg: 'bg-emerald-400', icon: CheckCircle },
            { label: 'Distracted',         pct: distractedPct, color: 'text-amber-400',   bg: 'bg-amber-400',   icon: AlertTriangle },
            { label: 'Sleeping / Absent',  pct: sleepingPct,   color: 'text-slate-400',   bg: 'bg-slate-400',   icon: Moon },
          ].map(({ label, pct, color, bg, icon: Icon }) => (
            <div key={label} className="bg-surface rounded-xl p-4 text-center">
              <Icon size={18} className={`${color} mx-auto mb-2`} />
              <p className={`text-2xl font-bold ${color}`}>{pct}%</p>
              <p className="text-xs text-slate-500 mt-0.5">{label}</p>
              <div className="mt-2 h-1 bg-surface-border rounded-full overflow-hidden">
                <div className={`h-full ${bg} rounded-full`} style={{ width: `${pct}%` }} />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Stat chips */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          { label: 'Frames Analysed', value: results.total_frames_analyzed,                                               icon: Clock,      color: 'text-blue-400'   },
          { label: 'Duration',        value: results.duration_seconds ? `${Math.round(results.duration_seconds)}s` : '—', icon: Users,      color: 'text-slate-300'  },
          { label: 'Dominant State',  value: summary.dominant_behavior,                                                   icon: Brain,      color: 'text-primary-400' },
          { label: 'Students Tracked',value: studentResults.length > 0 ? studentResults.length : results.results?.[0]?.student_count ?? '—', icon: Users, color: 'text-violet-400' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="stat-card">
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">{label}</span>
              <Icon size={16} className={color} />
            </div>
            <p className={`text-xl font-bold truncate ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Attention breakdown donut */}
        <div className="card">
          <h2 className="text-base font-semibold text-white mb-1">Attention Breakdown</h2>
          <p className="text-xs text-slate-500 mb-4">Total seconds in each state across the video</p>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={65}
                outerRadius={100}
                paddingAngle={3}
                dataKey="value"
              >
                {pieData.map((entry) => (
                  <Cell key={entry.name} fill={BEHAVIOR_COLORS[entry.name] ?? '#6366f1'} />
                ))}
              </Pie>
              <Tooltip content={<PieTooltip />} />
              <Legend
                iconType="circle"
                iconSize={8}
                formatter={(v) => <span className="text-xs text-slate-300">{v}</span>}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Attention over time area chart */}
        <div className="card">
          <h2 className="text-base font-semibold text-white mb-1">Attention Over Time</h2>
          <p className="text-xs text-slate-500 mb-4">How attentive the class was at each point in the video</p>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={lineData} margin={{ top: 5, right: 10, bottom: 5, left: -15 }}>
              <defs>
                <linearGradient id="attGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#6366f1" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis
                dataKey="t"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
                tickFormatter={(v) => `${v}s`}
              />
              <YAxis
                tickFormatter={(v) => `${Math.round(v * 100)}%`}
                tick={{ fill: '#94a3b8', fontSize: 11 }}
                domain={[0, 1]}
              />
              <Tooltip content={<AreaTooltip />} />
              <Area
                type="monotone"
                dataKey="score"
                stroke="#6366f1"
                strokeWidth={2}
                fill="url(#attGrad)"
                dot={false}
                activeDot={{ r: 4, fill: '#6366f1' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ── Per-student breakdown ─────────────────────────────────────────── */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <h2 className="text-lg font-semibold text-white">Student Breakdown</h2>
          {studentResults.length > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-primary-500/20 text-primary-300 font-medium">
              {studentResults.length} tracked
            </span>
          )}
        </div>
        <p className="text-xs text-slate-500 mb-4">Individual attention stats per detected student (DeepSORT ID)</p>

        {studentResults.length === 0 ? (
          <div className="card border-dashed border-slate-700 text-center py-10">
            <Users size={32} className="text-slate-600 mx-auto mb-2" />
            <p className="text-slate-400 text-sm">No per-student data available.</p>
            <p className="text-slate-600 text-xs mt-1">Re-process the video to generate individual student stats.</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {studentResults.map(student => (
              <StudentCard key={student.track_id} student={student} />
            ))}
          </div>
        )}
      </div>

      {/* ── Annotated Results Video ───────────────────────────────────────── */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <h2 className="text-lg font-semibold text-white">Annotated Results Video</h2>
          <span className="text-xs px-2 py-0.5 rounded-full bg-violet-500/20 text-violet-300 font-medium">AI Output</span>
        </div>
        <p className="text-xs text-slate-500 mb-4">The original video with bounding boxes and behavior labels drawn by the model</p>
        <div className="card p-0 overflow-hidden">
          <video
            key={videoId}
            controls
            className="w-full max-h-[520px] bg-black"
            onError={(e) => { e.target.closest('.card').innerHTML = '<p class="text-slate-500 text-sm text-center py-10 px-4">Annotated video not available. Re-process the video to generate it.</p>' }}
          >
            <source src={`/api/result-video/${videoId}`} type="video/mp4" />
          </video>
          <div className="flex items-center justify-end gap-2 px-4 py-2 border-t border-surface-border">
            <a
              href={`/api/result-video/${videoId}`}
              download={`result_${results.filename}`}
              className="flex items-center gap-1.5 text-xs text-primary-400 hover:text-primary-300 transition-colors"
            >
              <Download size={13} /> Download annotated video
            </a>
          </div>
        </div>
      </div>
    </div>
  )
}
