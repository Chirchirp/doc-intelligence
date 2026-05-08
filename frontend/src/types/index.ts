// ─── Auth Types ───────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  full_name: string
  role: 'admin' | 'manager' | 'viewer'
  organisation?: string
  created_at: string
  is_active: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  password: string
  full_name: string
  organisation?: string
}

// ─── Document Types ───────────────────────────────────────────────────────────

export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed'
export type ModuleTag = 'bid' | 'contract' | 'policy' | 'research' | 'knowledge' | 'executive' | 'general'

export interface Document {
  id: string
  filename: string
  original_filename: string
  file_type: string
  file_size: number
  status: DocumentStatus
  chunk_count: number
  page_count?: number
  module_tag?: ModuleTag
  created_at: string
  error_message?: string
}

export interface DocumentListResponse {
  documents: Document[]
  total: number
}

// ─── Query Types ──────────────────────────────────────────────────────────────

export interface Citation {
  chunk_id: string
  document_id: string
  document_name: string
  page_number?: number
  section_title?: string
  excerpt: string
  relevance_score: number
}

export interface QueryResponse {
  id: string
  question: string
  answer: string
  citations: Citation[]
  module: string
  retrieval_time_ms: number
  llm_time_ms: number
  total_time_ms: number
  tokens_used: number
  chunks_retrieved: number
  created_at: string
}

export interface QueryHistoryResponse {
  queries: QueryResponse[]
  total: number
}

// ─── UI Types ─────────────────────────────────────────────────────────────────

export type ToastType = 'success' | 'error' | 'warning' | 'info'

export interface Toast {
  id: string
  type: ToastType
  message: string
}

export interface NavItem {
  label: string
  path: string
  icon: string
}
