import { create } from 'zustand'
import type { User } from '../types'
import { authApi } from '../api/client'
import axios from 'axios'

interface AuthState {
  user: User | null
  isLoading: boolean
  error: string | null
  login: (email: string, password: string) => Promise<void>
  register: (
    email: string,
    username: string,
    password: string,
    fullName?: string
  ) => Promise<void>
  logout: () => void
  clearError: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoading: false,
  error: null,

  login: async (email, password) => {
    set({ isLoading: true, error: null })
    try {
      const tokens = await authApi.login({ email, password })
      localStorage.setItem('access_token', tokens.access_token)
      localStorage.setItem('refresh_token', tokens.refresh_token)
      // Decode user from token
      const payload = JSON.parse(atob(tokens.access_token.split('.')[1]))
      set({
        user: {
          id: payload.sub,
          email: payload.email,
          role: payload.role,
          username: '',
          is_active: true,
          created_at: '',
        },
        isLoading: false,
      })
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail || err.message
        : 'Login failed'
      set({ error: msg, isLoading: false })
      throw err
    }
  },

  register: async (email, username, password, fullName) => {
    set({ isLoading: true, error: null })
    try {
      await authApi.register({ email, username, password, full_name: fullName })
      set({ isLoading: false })
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail || err.message
        : 'Registration failed'
      set({ error: msg, isLoading: false })
      throw err
    }
  },

  logout: () => {
    localStorage.clear()
    set({ user: null })
  },

  clearError: () => set({ error: null }),
}))

// Rehydrate from token on load
const token = localStorage.getItem('access_token')
if (token) {
  try {
    const payload = JSON.parse(atob(token.split('.')[1]))
    if (payload.exp > Date.now() / 1000) {
      useAuthStore.setState({
        user: {
          id: payload.sub,
          email: payload.email,
          role: payload.role,
          username: '',
          is_active: true,
          created_at: '',
        },
      })
    } else {
      localStorage.clear()
    }
  } catch {
    localStorage.clear()
  }
}
