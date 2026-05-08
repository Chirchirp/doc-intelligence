import { create } from 'zustand'
import type { User } from '@/types'
import { authApi, getErrorMessage } from '@/utils/api'

interface AuthState {
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean
  error: string | null
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, fullName: string, organisation?: string) => Promise<void>
  logout: () => void
  fetchMe: () => Promise<void>
  clearError: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoading: false,
  isAuthenticated: !!localStorage.getItem('access_token'),
  error: null,

  login: async (email, password) => {
    set({ isLoading: true, error: null })
    try {
      await authApi.login({ email, password })
      const user = await authApi.me()
      set({ user, isAuthenticated: true, isLoading: false })
    } catch (err) {
      set({ error: getErrorMessage(err), isLoading: false, isAuthenticated: false })
      throw err
    }
  },

  register: async (email, password, fullName, organisation) => {
    set({ isLoading: true, error: null })
    try {
      await authApi.register({ email, password, full_name: fullName, organisation })
      await authApi.login({ email, password })
      const user = await authApi.me()
      set({ user, isAuthenticated: true, isLoading: false })
    } catch (err) {
      set({ error: getErrorMessage(err), isLoading: false })
      throw err
    }
  },

  logout: () => {
    authApi.logout()
    set({ user: null, isAuthenticated: false })
  },

  fetchMe: async () => {
    const token = localStorage.getItem('access_token')
    if (!token) {
      set({ isAuthenticated: false })
      return
    }
    try {
      const user = await authApi.me()
      set({ user, isAuthenticated: true })
    } catch {
      set({ isAuthenticated: false, user: null })
      localStorage.removeItem('access_token')
    }
  },

  clearError: () => set({ error: null }),
}))
