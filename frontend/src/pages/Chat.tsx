import { useState, useRef, useEffect, FormEvent } from 'react'
import { queryApi, getErrorMessage } from '@/utils/api'
import type { QueryResponse, ModuleTag, Citation } from '@/types'
import ReactMarkdown from 'react-markdown'
import {
  Send, Brain, FileText, ThumbsUp, ThumbsDown, Loader2,
  Clock, Zap, ChevronDown, BookOpen, MessageSquare, X
} from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import clsx from 'clsx'

const MODULE_OPTIONS: { value: ModuleTag | 'general'; label: string; description: string }[] = [
  { value: 'general', label: 'All Documents', description: 'Search across everything' },
  { value: 'bid', label: 'Bid & Tender', description: 'RFPs, proposals, tenders' },
  { value: 'contract', label: 'Contracts', description: 'Agreements, obligations' },
  { value: 'policy', label: 'Policies', description: 'HR, compliance, regulations' },
  { value: 'research', label: 'Research', description: 'Reports, analysis, due diligence' },
  { value: 'knowledge', label: 'Knowledge Base', description: 'SOPs, project history' },
  { value: 'executive', label: 'Executive', description: 'Board packs, briefings' },
]

const SUGGESTIONS = [
  'What are the key technical requirements in this RFP?',
  'Summarise the payment terms and obligations',
  'What are the main compliance requirements?',
  'List any penalty clauses or risk items',
  'Draft a capability statement based on our documents',
]

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  result?: QueryResponse
  isLoading?: boolean
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [module, setModule] = useState<ModuleTag | 'general'>('general')
  const [isLoading, setIsLoading] = useState(false)
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSubmit = async (e?: FormEvent, overrideQuestion?: string) => {
    e?.preventDefault()
    const question = overrideQuestion || input.trim()
    if (!question || isLoading) return

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content: question,
    }
    const loadingMsg: Message = {
      id: crypto.randomUUID(),
      role: 'assistant',
      content: '',
      isLoading: true,
    }

    setMessages((prev) => [...prev, userMsg, loadingMsg])
    setInput('')
    setIsLoading(true)

    try {
      const result = await queryApi.submit(question, module)
      setMessages((prev) => prev.map((m) =>
        m.id === loadingMsg.id
          ? { ...m, content: result.answer, result, isLoading: false }
          : m
      ))
    } catch (err) {
      setMessages((prev) => prev.map((m) =>
        m.id === loadingMsg.id
          ? { ...m, content: `Error: ${getErrorMessage(err)}`, isLoading: false }
          : m
      ))
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleFeedback = async (queryId: string, feedback: 1 | -1) => {
    try {
      await queryApi.feedback(queryId, feedback)
      setMessages((prev) => prev.map((m) =>
        m.result?.id === queryId
          ? { ...m, result: { ...m.result!, _feedback: feedback } as any }
          : m
      ))
    } catch { /* silent */ }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  return (
    <div className="flex h-screen flex-col">
      {/* Header */}
      <div className="px-5 py-4 border-b border-gray-100 bg-white flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2.5">
          <Brain size={18} className="text-navy-600" />
          <h1 className="text-sm font-semibold text-gray-800">Ask AI</h1>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-500">Searching:</label>
          <div className="relative">
            <select
              value={module}
              onChange={(e) => setModule(e.target.value as ModuleTag)}
              className="appearance-none text-xs border border-gray-200 rounded-lg px-3 py-1.5 pr-7 bg-white text-gray-700 focus:outline-none focus:ring-2 focus:ring-navy-500"
            >
              {MODULE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
            <ChevronDown size={11} className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4">
        {messages.length === 0 ? (
          <div className="max-w-2xl mx-auto mt-8">
            <div className="text-center mb-8">
              <div className="w-12 h-12 bg-navy-50 rounded-2xl flex items-center justify-center mx-auto mb-3">
                <Brain size={22} className="text-navy-600" />
              </div>
              <h2 className="text-base font-semibold text-gray-800">What would you like to know?</h2>
              <p className="text-sm text-gray-400 mt-1">Ask anything about your uploaded documents</p>
            </div>
            <div className="grid grid-cols-1 gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => handleSubmit(undefined, s)}
                  className="text-left p-3.5 rounded-xl border border-gray-100 hover:border-navy-200 hover:bg-navy-50 transition-all group"
                >
                  <div className="flex items-start gap-2.5">
                    <MessageSquare size={13} className="text-gray-300 group-hover:text-navy-400 mt-0.5 flex-shrink-0" />
                    <span className="text-sm text-gray-600 group-hover:text-navy-700">{s}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={clsx('animate-slide-up', msg.role === 'user' ? 'flex justify-end' : 'flex justify-start')}
              >
                {msg.role === 'user' ? (
                  <div className="max-w-lg bg-navy-600 text-white rounded-2xl rounded-tr-sm px-4 py-3">
                    <p className="text-sm leading-relaxed">{msg.content}</p>
                  </div>
                ) : (
                  <div className="flex-1 max-w-2xl">
                    <div className="flex items-start gap-2.5">
                      <div className="w-6 h-6 bg-navy-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                        <Brain size={12} className="text-navy-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        {msg.isLoading ? (
                          <div className="flex items-center gap-2 py-2">
                            <div className="flex gap-1">
                              {[0, 1, 2].map((i) => (
                                <div key={i} className="w-1.5 h-1.5 bg-navy-400 rounded-full animate-bounce"
                                  style={{ animationDelay: `${i * 0.15}s` }} />
                              ))}
                            </div>
                            <span className="text-xs text-gray-400">Searching documents…</span>
                          </div>
                        ) : (
                          <>
                            {/* Answer */}
                            <div className="prose prose-sm max-w-none text-gray-800 leading-relaxed">
                              <ReactMarkdown>{msg.content}</ReactMarkdown>
                            </div>

                            {/* Citations */}
                            {msg.result && msg.result.citations.length > 0 && (
                              <div className="mt-3 border-t border-gray-100 pt-3">
                                <p className="text-[11px] font-semibold text-gray-400 uppercase tracking-wider mb-2">
                                  Sources ({msg.result.citations.length})
                                </p>
                                <div className="flex flex-wrap gap-1.5">
                                  {msg.result.citations.map((c, i) => (
                                    <button
                                      key={c.chunk_id}
                                      onClick={() => setSelectedCitation(c)}
                                      className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-gray-50 border border-gray-100 hover:border-navy-200 hover:bg-navy-50 transition-all group"
                                    >
                                      <FileText size={11} className="text-gray-400 group-hover:text-navy-500" />
                                      <span className="text-[11px] text-gray-600 group-hover:text-navy-700 max-w-[160px] truncate">
                                        {c.document_name}
                                        {c.page_number ? ` · p.${c.page_number}` : ''}
                                      </span>
                                    </button>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Metrics & feedback */}
                            {msg.result && (
                              <div className="mt-2 flex items-center gap-3">
                                <span className="flex items-center gap-1 text-[11px] text-gray-400">
                                  <Zap size={10} />
                                  {(msg.result.total_time_ms / 1000).toFixed(1)}s
                                </span>
                                <span className="text-[11px] text-gray-400">
                                  {msg.result.tokens_used} tokens
                                </span>
                                <div className="ml-auto flex items-center gap-1">
                                  <button
                                    onClick={() => handleFeedback(msg.result!.id, 1)}
                                    className="p-1 rounded hover:bg-green-50 text-gray-300 hover:text-green-500 transition-colors"
                                  >
                                    <ThumbsUp size={12} />
                                  </button>
                                  <button
                                    onClick={() => handleFeedback(msg.result!.id, -1)}
                                    className="p-1 rounded hover:bg-red-50 text-gray-300 hover:text-red-400 transition-colors"
                                  >
                                    <ThumbsDown size={12} />
                                  </button>
                                </div>
                              </div>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="px-4 py-4 border-t border-gray-100 bg-white flex-shrink-0">
        <div className="max-w-3xl mx-auto">
          <form onSubmit={handleSubmit} className="flex items-end gap-2">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question about your documents… (Enter to send, Shift+Enter for new line)"
                rows={1}
                className="input-field resize-none pr-12 py-3 min-h-[46px] max-h-32"
                style={{ height: 'auto' }}
                onInput={(e) => {
                  const t = e.currentTarget
                  t.style.height = 'auto'
                  t.style.height = Math.min(t.scrollHeight, 128) + 'px'
                }}
                disabled={isLoading}
              />
            </div>
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="btn-primary flex-shrink-0 w-11 h-11 flex items-center justify-center p-0 rounded-lg"
            >
              {isLoading
                ? <Loader2 size={16} className="animate-spin" />
                : <Send size={15} />
              }
            </button>
          </form>
          <p className="text-[11px] text-gray-400 mt-1.5 text-center">
            Answers are grounded in your uploaded documents only
          </p>
        </div>
      </div>

      {/* Citation drawer */}
      {selectedCitation && (
        <div className="fixed inset-0 bg-black/30 z-50 flex items-end md:items-center justify-center p-4 animate-fade-in"
          onClick={() => setSelectedCitation(null)}>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[70vh] overflow-y-auto p-5 animate-slide-up"
            onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-2">
                <BookOpen size={16} className="text-navy-600" />
                <div>
                  <p className="text-sm font-semibold text-gray-800">{selectedCitation.document_name}</p>
                  <p className="text-xs text-gray-400">
                    {selectedCitation.page_number ? `Page ${selectedCitation.page_number}` : ''}
                    {selectedCitation.section_title ? ` · ${selectedCitation.section_title}` : ''}
                    {' · '}{Math.round(selectedCitation.relevance_score * 100)}% relevance
                  </p>
                </div>
              </div>
              <button onClick={() => setSelectedCitation(null)} className="p-1 rounded hover:bg-gray-100">
                <X size={15} className="text-gray-400" />
              </button>
            </div>
            <div className="bg-gray-50 rounded-xl p-4 border border-gray-100">
              <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap font-mono text-xs">
                {selectedCitation.excerpt}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
