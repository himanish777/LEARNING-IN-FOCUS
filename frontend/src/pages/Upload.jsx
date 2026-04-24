import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import api from '../api/client'
import toast from 'react-hot-toast'
import { Upload, Film, X, CheckCircle, Loader } from 'lucide-react'
import clsx from 'clsx'

const ACCEPTED = { 'video/*': ['.mp4', '.avi', '.mov', '.mkv', '.webm'] }
const MAX_SIZE  = 500 * 1024 * 1024  // 500 MB

export default function UploadPage() {
  const navigate = useNavigate()
  const [file,       setFile]       = useState(null)
  const [video,      setVideo]      = useState(null)  // uploaded VideoOut
  const [uploading,  setUploading]  = useState(false)
  const [processing, setProcessing] = useState(false)

  const onDrop = useCallback((accepted, rejected) => {
    if (rejected.length) {
      toast.error(rejected[0].errors[0]?.message ?? 'Invalid file')
      return
    }
    setFile(accepted[0])
    setVideo(null)
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxSize: MAX_SIZE,
    maxFiles: 1,
  })

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    const body = new FormData()
    body.append('file', file)
    try {
      const res = await api.post('/upload-video', body, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setVideo(res.data)
      toast.success('Video uploaded successfully!')
    } catch (err) {
      toast.error(err.response?.data?.detail ?? 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const handleProcess = async () => {
    if (!video) return
    setProcessing(true)
    try {
      await api.post(`/process-video/${video.id}`)
      toast.success('Processing started!')
      navigate(`/processing/${video.id}`)
    } catch (err) {
      toast.error(err.response?.data?.detail ?? 'Could not start processing')
      setProcessing(false)
    }
  }

  const fmtSize = (bytes) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <div className="p-8 max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Upload Video</h1>
        <p className="text-slate-400 text-sm mt-0.5">Upload a classroom recording for AI behaviour analysis</p>
      </div>

      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={clsx(
          'card cursor-pointer border-2 border-dashed transition-all duration-200 flex flex-col items-center py-12 gap-3',
          isDragActive
            ? 'border-primary-400 bg-primary-500/10'
            : 'border-surface-border hover:border-primary-500/60 hover:bg-surface-border/20'
        )}
      >
        <input {...getInputProps()} />
        <div className="w-14 h-14 rounded-2xl bg-primary-500/20 flex items-center justify-center">
          <Upload size={26} className="text-primary-400" />
        </div>
        {isDragActive ? (
          <p className="text-primary-300 font-medium">Drop it here…</p>
        ) : (
          <>
            <p className="text-slate-200 font-medium">Drop your video here, or <span className="text-primary-400">browse</span></p>
            <p className="text-xs text-slate-500">MP4, AVI, MOV, MKV, WebM — up to 500 MB</p>
          </>
        )}
      </div>

      {/* Selected file */}
      {file && (
        <div className="card flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-primary-500/20 flex items-center justify-center shrink-0">
            <Film size={20} className="text-primary-400" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-slate-200 truncate">{file.name}</p>
            <p className="text-xs text-slate-500">{fmtSize(file.size)}</p>
          </div>
          {!video && (
            <button
              onClick={(e) => { e.stopPropagation(); setFile(null) }}
              className="text-slate-500 hover:text-red-400 transition-colors"
            >
              <X size={18} />
            </button>
          )}
          {video && <CheckCircle size={20} className="text-emerald-400 shrink-0" />}
        </div>
      )}

      {/* Upload / Process buttons */}
      {file && !video && (
        <button
          onClick={handleUpload}
          disabled={uploading}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          {uploading ? <><Loader size={16} className="animate-spin" /> Uploading…</> : <><Upload size={16} /> Upload Video</>}
        </button>
      )}

      {video && (
        <div className="space-y-3">
          <div className="card bg-emerald-500/10 border-emerald-500/30 text-sm text-emerald-300 flex items-center gap-2">
            <CheckCircle size={16} />
            Video uploaded. Ready to process.
          </div>
          <button
            onClick={handleProcess}
            disabled={processing}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            {processing
              ? <><Loader size={16} className="animate-spin" /> Starting…</>
              : '🚀 Start AI Analysis'
            }
          </button>
        </div>
      )}
    </div>
  )
}
