import { useEffect, useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { documentsApi, getErrorMessage } from '@/utils/api'
import type { Document, ModuleTag } from '@/types'
import {
  Upload, FileText, Trash2, RefreshCw, CheckCircle2,
  Clock, AlertCircle, Loader2, X, ChevronDown, Info
} from 'lucide-react'
import { formatDistanceToNow, format } from 'date-fns'
import clsx from 'clsx'

const MODULE_OPTIONS: { value: ModuleTag; label: string }[] = [
  { value: 'bid', label: 'Bid & Tender' },
  { value: 'contract', label: 'Contract' },
  { value: 'policy', label: 'Policy' },
  { value: 'research', label: 'Research' },
  { value: 'knowledge', label: 'Knowledge Base' },
  { value: 'executive', label: 'Executive' },
  { value: 'general', label: 'General' },
]

interface UploadItem {
  file: File
  progress: number
  status: 'queued' | 'uploading' | 'done' | 'error'
  error?: string
  moduleTag: ModuleTag
}

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [uploads, setUploads] = useState<UploadItem[]>([])
  const [defaultModule, setDefaultModule] = useState<ModuleTag>('bid')
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null)
  const [polling, setPolling] = useState(false)

  const loadDocuments = useCallback(async () => {
    try {
      const res = await documentsApi.list()
      setDocuments(res.documents)
    } catch (err) {
      console.error(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDocuments()
  }, [loadDocuments])

  // Poll while any document is processing
  useEffect(() => {
    const hasProcessing = documents.some(
      (d) => d.status === 'processing' || d.status === 'pending'
    )
    if (hasProcessing && !polling) {
      setPolling(true)
      const interval = setInterval(loadDocuments, 4000)
      return () => { clearInterval(interval); setPolling(false) }
    }
  }, [documents, polling, loadDocuments])

  const onDrop = useCallback((accepted: File[]) => {
    const items: UploadItem[] = accepted.map((f) => ({
      file: f,
      progress: 0,
      status: 'queued',
      moduleTag: defaultModule,
    }))
    setUploads((prev) => [...prev, ...items])
    items.forEach((item, idx) => processUpload(item, uploads.length + idx))
  }, [defaultModule, uploads.length])

  const processUpload = async (item: UploadItem, index: number) => {
    setUploads((prev) => prev.map((u, i) =>
      i === index ? { ...u, status: 'uploading' } : u
    ))
    try {
      await documentsApi.upload(
        item.file,
        item.moduleTag,
        (pct) => setUploads((prev) =>
          prev.map((u, i) => i === index ? { ...u, progress: pct } : u)
        )
      )
      setUploads((prev) => prev.map((u, i) =>
        i === index ? { ...u, status: 'done', progress: 100 } : u
      ))
      loadDocuments()
    } catch (err) {
      setUploads((prev) => prev.map((u, i) =>
        i === index ? { ...u, status: 'error', error: getErrorMessage(err) } : u
      ))
    }
  }

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
    },
    maxSize: 50 * 1024 * 1024,
  })

  const handleDelete = async (id: string) => {
    try {
      await documentsApi.delete(id)
      setDocuments((prev) => prev.filter((d) => d.id !== id))
    } catch (err) {
      console.error(getErrorMessage(err))
    } finally {
      setDeleteConfirm(null)
    }
  }

  const statusIcon = (status: Document['status']) => {
    switch (status) {
      case 'ready': return <CheckCircle2 size={13} className="text-green-500" />
      case 'processing':
      case 'pending': return <Loader2 size={13} className="text-amber-500 animate-spin" />
      case 'failed': return <AlertCircle size={13} className="text-red-500" />
    }
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-gray-900">Documents</h1>
        <p className="text-sm text-gray-500 mt-0.5">
          Upload and manage your knowledge base documents
        </p>
      </div>

      {/* Upload Area */}
      <div className="card p-5 mb-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-gray-700">Upload Documents</h2>
          <div className="flex items-center gap-2">
            <label className="text-xs text-gray-500">Module:</label>
            <div className="relative">
              <select
                value={defaultModule}
                onChange={(e) => setDefaultModule(e.target.value as ModuleTag)}
                className="appearance-none text-xs border border-gray-200 rounded-lg px-3 py-1.5 pr-7 bg-white text-gray-700 focus:outline-none focus:ring-2 focus:ring-navy-500"
              >
                {MODULE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
              <ChevronDown size={12} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
            </div>
          </div>
        </div>

        <div
          {...getRootProps()}
          className={clsx(
            'border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200',
            isDragActive
              ? 'border-navy-400 bg-navy-50'
              : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
          )}
        >
          <input {...getInputProps()} />
          <Upload size={24} className={clsx('mx-auto mb-3', isDragActive ? 'text-navy-500' : 'text-gray-300')} />
          <p className="text-sm font-medium text-gray-600">
            {isDragActive ? 'Drop files here' : 'Drag & drop files, or click to browse'}
          </p>
          <p className="text-xs text-gray-400 mt-1">PDF, DOCX, TXT — up to 50MB each</p>
        </div>

        {/* Upload progress */}
        {uploads.length > 0 && (
          <div className="mt-4 space-y-2">
            {uploads.map((item, idx) => (
              <div key={idx} className="flex items-center gap-3 p-2.5 rounded-lg bg-gray-50">
                <FileText size={14} className="text-gray-400 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-gray-700 truncate">{item.file.name}</p>
                  {item.status === 'uploading' && (
                    <div className="mt-1 h-1 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-navy-500 transition-all duration-300"
                        style={{ width: `${item.progress}%` }}
                      />
                    </div>
                  )}
                  {item.status === 'error' && (
                    <p className="text-[11px] text-red-500 mt-0.5">{item.error}</p>
                  )}
                </div>
                <span className={clsx('text-[11px] font-medium', {
                  'text-gray-400': item.status === 'queued',
                  'text-amber-500': item.status === 'uploading',
                  'text-green-500': item.status === 'done',
                  'text-red-500': item.status === 'error',
                })}>
                  {item.status === 'uploading' ? `${item.progress}%` : item.status}
                </span>
                {(item.status === 'done' || item.status === 'error') && (
                  <button onClick={() => setUploads((p) => p.filter((_, i) => i !== idx))}>
                    <X size={13} className="text-gray-400 hover:text-gray-600" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Document list */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-gray-700">
            Knowledge Base
            {!loading && <span className="ml-2 text-gray-400 font-normal">({documents.length})</span>}
          </h2>
          <button onClick={loadDocuments} className="btn-ghost p-1.5">
            <RefreshCw size={14} className={clsx(polling && 'animate-spin')} />
          </button>
        </div>

        {loading ? (
          <div className="p-8 text-center">
            <Loader2 size={20} className="animate-spin text-gray-300 mx-auto mb-2" />
            <p className="text-xs text-gray-400">Loading documents…</p>
          </div>
        ) : documents.length === 0 ? (
          <div className="p-10 text-center">
            <FileText size={28} className="text-gray-200 mx-auto mb-3" />
            <p className="text-sm text-gray-500 font-medium">No documents yet</p>
            <p className="text-xs text-gray-400 mt-1">Upload your first document to start querying</p>
          </div>
        ) : (
          <div className="divide-y divide-gray-50">
            {documents.map((doc) => (
              <div key={doc.id} className="px-5 py-3.5 flex items-center gap-4 hover:bg-gray-50 group">
                <div className="w-8 h-8 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
                  <FileText size={15} className="text-gray-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-800 truncate">{doc.original_filename}</p>
                  <div className="flex items-center gap-3 mt-0.5">
                    <span className="text-[11px] text-gray-400">{formatSize(doc.file_size)}</span>
                    {doc.page_count && (
                      <span className="text-[11px] text-gray-400">{doc.page_count} pages</span>
                    )}
                    {doc.chunk_count > 0 && (
                      <span className="text-[11px] text-gray-400">{doc.chunk_count} chunks</span>
                    )}
                    <span className="text-[11px] text-gray-400">
                      {formatDistanceToNow(new Date(doc.created_at), { addSuffix: true })}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2 flex-shrink-0">
                  {doc.module_tag && doc.module_tag !== 'general' && (
                    <span className="badge bg-navy-50 text-navy-600 text-[10px]">{doc.module_tag}</span>
                  )}
                  <div className="flex items-center gap-1.5">
                    {statusIcon(doc.status)}
                    <span className={clsx('text-xs font-medium', {
                      'text-green-600': doc.status === 'ready',
                      'text-amber-600': doc.status === 'processing' || doc.status === 'pending',
                      'text-red-600': doc.status === 'failed',
                    })}>
                      {doc.status}
                    </span>
                  </div>

                  {deleteConfirm === doc.id ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => handleDelete(doc.id)}
                        className="text-[11px] text-red-600 font-medium hover:text-red-700 px-2 py-1 rounded bg-red-50"
                      >
                        Delete
                      </button>
                      <button
                        onClick={() => setDeleteConfirm(null)}
                        className="text-[11px] text-gray-500 hover:text-gray-700 px-2 py-1 rounded bg-gray-100"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={() => setDeleteConfirm(doc.id)}
                      className="opacity-0 group-hover:opacity-100 p-1.5 rounded hover:bg-red-50 text-gray-400 hover:text-red-500 transition-all"
                    >
                      <Trash2 size={13} />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
