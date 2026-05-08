import axios, { AxiosInstance, AxiosError } from 'axios'
import type { TokenResponse, LoginRequest, RegisterRequest, User, Document, DocumentListResponse, QueryResponse, QueryHistoryResponse } from '@/types'

const BASE_URL = import.meta.env.VITE_API_URL || ''

// ─── Axios Instance ───────────────────────────────────────────────────────────

const api: AxiosInstance = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  timeout: 60000,  // 60s for LLM calls
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT from localStorage on every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 → auto logout
api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// ─── Auth API ─────────────────────────────────────────────────────────────────

export const authApi = {
  register: async (data: RegisterRequest): Promise<User> => {
    const res = await api.post<User>('/auth/register', data)
    return res.data
  },

  login: async (data: LoginRequest): Promise<TokenResponse> => {
    const res = await api.post<TokenResponse>('/auth/login', data)
    localStorage.setItem('access_token', res.data.access_token)
    localStorage.setItem('refresh_token', res.data.refresh_token)
    return res.data
  },

  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    window.location.href = '/login'
  },

  me: async (): Promise<User> => {
    const res = await api.get<User>('/auth/me')
    return res.data
  },
}

// ─── Documents API ────────────────────────────────────────────────────────────

export const documentsApi = {
  upload: async (file: File, moduleTag = 'general', onProgress?: (pct: number) => void): Promise<Document> => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('module_tag', moduleTag)

    const res = await api.post<Document>('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (e.total && onProgress) {
          onProgress(Math.round((e.loaded / e.total) * 100))
        }
      },
    })
    return res.data
  },

  list: async (statusFilter?: string, moduleFilter?: string): Promise<DocumentListResponse> => {
    const params: Record<string, string> = {}
    if (statusFilter) params.status_filter = statusFilter
    if (moduleFilter) params.module_filter = moduleFilter
    const res = await api.get<DocumentListResponse>('/documents/', { params })
    return res.data
  },

  get: async (id: string): Promise<Document> => {
    const res = await api.get<Document>(`/documents/${id}`)
    return res.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/documents/${id}`)
  },
}

// ─── Query API ────────────────────────────────────────────────────────────────

export const queryApi = {
  submit: async (question: string, module = 'general'): Promise<QueryResponse> => {
    const res = await api.post<QueryResponse>('/query/', { question, module })
    return res.data
  },

  history: async (limit = 20, module?: string): Promise<QueryHistoryResponse> => {
    const params: Record<string, string | number> = { limit }
    if (module) params.module = module
    const res = await api.get<QueryHistoryResponse>('/query/history', { params })
    return res.data
  },

  feedback: async (queryId: string, feedback: 1 | -1): Promise<void> => {
    await api.post(`/query/${queryId}/feedback`, { feedback })
  },
}

// ─── Error helper ─────────────────────────────────────────────────────────────

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.detail)) return data.detail[0]?.msg || 'Validation error'
    if (data?.message) return data.message
    return error.message
  }
  if (error instanceof Error) return error.message
  return 'An unexpected error occurred'
}

export default api
