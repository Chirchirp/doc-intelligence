import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuthStore } from '@/hooks/useAuth'
import { documentsApi, queryApi, getErrorMessage } from '@/utils/api'
import type { Document, QueryResponse } from '@/types'
import {
  FileText, MessageSquare, CheckCircle2, Clock, AlertCircle,
  ArrowRight, Upload, Brain, TrendingUp, Zap
} from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

export default function DashboardPage() {
  const { user } = useAuthStore()
  const [docs, setDocs] = useState<Document[]>([])
  const [recentQueries, setRecentQueries] = useState<QueryResponse[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      try {
        const [docsRes, queriesRes] = await Promise.all([
          documentsApi.list(),
          queryApi.history(5),
        ])
        setDocs(docsRes.documents)
        setRecentQueries(queriesRes.queries)
      } catch (err) {
        console.error(getErrorMessage(err))
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const readyDocs = docs.filter((d) => d.status === 'ready').length
  const processingDocs = docs.filter((d) => d.status === 'processing' || d.status === 'pending').length
  const avgResponseMs = recentQueries.length
    ? Math.round(recentQueries.reduce((s, q) => s + q.total_time_ms, 0) / recentQueries.length)
    : 0

  const stats = [
    { label: 'Documents Ready', value: readyDocs, icon: FileText, color: 'text-blue-600', bg: 'bg-blue-50' },
    { label: 'Processing', value: processingDocs, icon: Clock, color: 'text-amber-600', bg: 'bg-amber-50' },
    { label: 'Queries Today', value: recentQueries.length, icon: MessageSquare, color: 'text-green-600', bg: 'bg-green-50' },
    { label: 'Avg Response', value: avgResponseMs ? `${(avgResponseMs / 1000).toFixed(1)}s` : '—', icon: Zap, color: 'text-purple-600', bg: 'bg-purple-50' },
  ]

  const statusBadge = (status: Document['status']) => {
    const map = {
      ready: 'bg-green-50 text-green-700',
      processing: 'bg-amber-50 text-amber-700',
      pending: 'bg-gray-50 text-gray-500',
      failed: 'bg-red-50 text-red-600',
    }
    return map[status]
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-xl font-bold text-gray-900">
          Good {getGreeting()}, {user?.full_name?.split(' ')[0]}
        </h1>
        <p className="text-sm text-gray-500 mt-0.5">
          Your document intelligence workspace
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        {stats.map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} className="card p-4">
            <div className={`w-8 h-8 rounded-lg ${bg} flex items-center justify-center mb-3`}>
              <Icon size={16} className={color} />
            </div>
            <p className="text-2xl font-bold text-gray-900">{loading ? '—' : value}</p>
            <p className="text-xs text-gray-500 mt-0.5">{label}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        {/* Quick actions */}
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-3">Quick Actions</h2>
          <div className="space-y-2">
            <Link to="/documents" className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-50 transition-colors group">
              <div className="w-8 h-8 bg-navy-50 rounded-lg flex items-center justify-center">
                <Upload size={15} className="text-navy-600" />
              </div>
              <div className="flex-1">
                <p className="text-xs font-medium text-gray-800">Upload Documents</p>
                <p className="text-[11px] text-gray-400">Add to knowledge base</p>
              </div>
              <ArrowRight size={13} className="text-gray-300 group-hover:text-gray-500" />
            </Link>
            <Link to="/chat" className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-50 transition-colors group">
              <div className="w-8 h-8 bg-accent-50 rounded-lg flex items-center justify-center">
                <Brain size={15} className="text-accent-600" />
              </div>
              <div className="flex-1">
                <p className="text-xs font-medium text-gray-800">Ask AI</p>
                <p className="text-[11px] text-gray-400">Query your documents</p>
              </div>
              <ArrowRight size={13} className="text-gray-300 group-hover:text-gray-500" />
            </Link>
          </div>
        </div>

        {/* Recent documents */}
        <div className="card p-5 md:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-gray-700">Recent Documents</h2>
            <Link to="/documents" className="text-xs text-navy-600 hover:underline">View all</Link>
          </div>
          {loading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-10 bg-gray-100 rounded-lg animate-pulse" />
              ))}
            </div>
          ) : docs.length === 0 ? (
            <div className="text-center py-6">
              <FileText size={24} className="text-gray-200 mx-auto mb-2" />
              <p className="text-xs text-gray-400">No documents yet</p>
              <Link to="/documents" className="text-xs text-navy-600 hover:underline mt-1 block">Upload your first document</Link>
            </div>
          ) : (
            <div className="space-y-1.5">
              {docs.slice(0, 4).map((doc) => (
                <div key={doc.id} className="flex items-center gap-3 p-2.5 rounded-lg hover:bg-gray-50">
                  <FileText size={14} className="text-gray-400 flex-shrink-0" />
                  <span className="text-xs text-gray-700 flex-1 truncate">{doc.original_filename}</span>
                  <span className={`badge ${statusBadge(doc.status)}`}>{doc.status}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Recent queries */}
      {recentQueries.length > 0 && (
        <div className="card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-gray-700">Recent Questions</h2>
            <Link to="/chat" className="text-xs text-navy-600 hover:underline">Ask more</Link>
          </div>
          <div className="space-y-2">
            {recentQueries.slice(0, 3).map((q) => (
              <div key={q.id} className="p-3 rounded-lg bg-gray-50 border border-gray-100">
                <p className="text-xs font-medium text-gray-700 truncate">{q.question}</p>
                <div className="flex items-center gap-3 mt-1.5">
                  <span className="text-[11px] text-gray-400">
                    {formatDistanceToNow(new Date(q.created_at), { addSuffix: true })}
                  </span>
                  <span className="text-[11px] text-gray-400">
                    {q.citations.length} source{q.citations.length !== 1 ? 's' : ''}
                  </span>
                  <span className="text-[11px] text-gray-400">
                    {(q.total_time_ms / 1000).toFixed(1)}s
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function getGreeting() {
  const h = new Date().getHours()
  if (h < 12) return 'morning'
  if (h < 17) return 'afternoon'
  return 'evening'
}
