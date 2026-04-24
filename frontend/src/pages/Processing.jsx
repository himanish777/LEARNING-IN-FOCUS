import { useEffect, useRef, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../api/client'
import { Loader, CheckCircle, AlertTriangle, Brain } from 'lucide-react'
import clsx from 'clsx'

const STEPS = [
  'Extracting Frames',
  'Detecting Students (YOLO)',
  'Classifying Behavior (Swin)',
  'Saving Results',
]

function getStepIndex(currentStep) {
  const idx = STEPS.findIndex(s => s === currentStep)
  return idx >= 0 ? idx : 0
}

export default function Processing() {
  const { videoId } = useParams()
  const navigate    = useNavigate()
  const [status, setStatus] = useState(null)
  const [error,  setError]  = useState(null)
  const pollRef = useRef(null)

  // If status is pending, trigger processing automatically
  const startIfPending = useCallback(async () => {
    try { await api.post(`/process-video/${videoId}`) } catch { /* already processing */ }
  }, [videoId])

  const poll = useCallback(async () => {
    try {
      const res = await api.get(`/video-status/${videoId}`)
      const st = res.data
      setStatus(st)

      if (st.status === 'completed') {
        clearInterval(pollRef.current)
        setTimeout(() => navigate(`/results/${videoId}`), 1000)
      } else if (st.status === 'failed') {
        clearInterval(pollRef.current)
        setError(st.current_step ?? 'Processing failed')
      } else if (st.status === 'pending') {
        await startIfPending()
      }
    } catch (err) {
      clearInterval(pollRef.current)
      setError(err.response?.data?.detail ?? 'Could not fetch status')
    }
  }, [videoId, navigate, startIfPending])

  useEffect(() => {
    poll()
    pollRef.current = setInterval(poll, 2000)
    return () => clearInterval(pollRef.current)
  }, [poll])

  const progress     = status?.progress ?? 0
  const currentStep  = status?.current_step ?? 'Initialising…'
  const stepIdx      = getStepIndex(currentStep)

  return (
    <div className="flex flex-col items-center justify-center min-h-screen p-8">
      <div className="w-full max-w-lg space-y-8">
        {/* Icon + title */}
        <div className="text-center space-y-2">
          <div className="w-16 h-16 rounded-2xl bg-primary-500/20 flex items-center justify-center mx-auto">
            {error
              ? <AlertTriangle size={30} className="text-red-400" />
              : status?.status === 'completed'
                ? <CheckCircle size={30} className="text-emerald-400" />
                : <Brain size={30} className="text-primary-400 animate-pulse" />
            }
          </div>
          <h1 className="text-2xl font-bold text-white">
            {error ? 'Processing Failed' : status?.status === 'completed' ? 'Analysis Complete!' : 'Analysing Video…'}
          </h1>
          {!error && <p className="text-slate-400 text-sm">AI pipeline running — this usually takes under a minute</p>}
        </div>

        {/* Error state */}
        {error && (
          <div className="card border-red-500/30 bg-red-500/10 text-red-300 text-sm">
            {error}
          </div>
        )}

        {/* Progress */}
        {!error && (
          <div className="card space-y-5">
            {/* Bar */}
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-slate-300 font-medium">{currentStep}</span>
                <span className="text-primary-400 font-bold">{progress}%</span>
              </div>
              <div className="h-3 bg-surface rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-primary-600 to-primary-400 rounded-full transition-all duration-500"
                  style={{ width: `${progress}%` }}
                />
              </div>
              {status?.total_frames != null && (
                <p className="text-xs text-slate-500 mt-1.5">
                  {status.processed_frames} / {status.total_frames} frames
                </p>
              )}
            </div>

            {/* Step indicators */}
            <div className="space-y-2.5">
              {STEPS.map((step, i) => {
                const done    = i < stepIdx || status?.status === 'completed'
                const active  = i === stepIdx && status?.status === 'processing'
                return (
                  <div key={step} className={clsx('flex items-center gap-3 text-sm', done ? 'text-emerald-400' : active ? 'text-white' : 'text-slate-500')}>
                    {done ? (
                      <CheckCircle size={16} />
                    ) : active ? (
                      <Loader size={16} className="animate-spin text-primary-400" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border border-current opacity-40" />
                    )}
                    {step}
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Redirect hint */}
        {status?.status === 'completed' && (
          <p className="text-center text-slate-400 text-sm">
            Redirecting to results…
          </p>
        )}
      </div>
    </div>
  )
}
