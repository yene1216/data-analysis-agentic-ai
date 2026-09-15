import axios from 'axios'
import type {
  User,
  Workspace,
  Dataset,
  Conversation,
  Message,
  AgentRun,
  TokenResponse,
} from '../types'

const api = axios.create({
  baseURL: `${import.meta.env.VITE_API_URL}/api/v1`,
  timeout: 30000,
})

// Auth interceptor
api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem('access_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  async (err) => {
    if (err.response?.status === 401 && !err.config._retry) {
      err.config._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post<TokenResponse>(
            `${import.meta.env.VITE_API_URL}/api/v1/auth/refresh`,
            null,
            { params: { refresh_token: refresh } }
          )
          localStorage.setItem('access_token', data.access_token)
          localStorage.setItem('refresh_token', data.refresh_token)
          err.config.headers.Authorization = `Bearer ${data.access_token}`
          return api(err.config)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(err)
  }
)

// Auth
export const authApi = {
  register: (d: {
    email: string
    username: string
    password: string
    full_name?: string
  }) => api.post<User>('/auth/register', d).then((r) => r.data),
  login: (d: { email: string; password: string }) =>
    api.post<TokenResponse>('/auth/login', d).then((r) => r.data),
}

// Workspaces
export const workspaceApi = {
  list: () => api.get<Workspace[]>('/workspaces').then((r) => r.data),
  create: (d: { name: string; description?: string }) =>
    api.post<Workspace>('/workspaces', d).then((r) => r.data),
  get: (id: string) =>
    api.get<Workspace>(`/workspaces/${id}`).then((r) => r.data),
  delete: (id: string) => api.delete(`/workspaces/${id}`),
}

// Datasets
export const datasetApi = {
  list: (workspaceId: string) =>
    api
      .get<{
        datasets: Dataset[]
        total: number
      }>('/datasets', { params: { workspace_id: workspaceId } })
      .then((r) => r.data),
  get: (id: string) => api.get<Dataset>(`/datasets/${id}`).then((r) => r.data),
  profile: (id: string) =>
    api.get(`/datasets/${id}/profile`).then((r) => r.data),
  preview: (id: string, rows = 50) =>
    api
      .get(`/datasets/${id}/preview`, { params: { rows } })
      .then((r) => r.data),
  upload: (workspaceId: string, file: File, name?: string) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('workspace_id', workspaceId)
    if (name) fd.append('name', name)
    return api
      .post<Dataset>('/datasets/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      })
      .then((r) => r.data)
  },
}

// Conversations
export const chatApi = {
  createConversation: (d: {
    workspace_id: string
    title?: string
    active_dataset_id?: string
  }) => api.post<Conversation>('/chat/conversations', d).then((r) => r.data),
  getMessages: (convId: string) =>
    api
      .get<Message[]>(`/chat/conversations/${convId}/messages`)
      .then((r) => r.data),
  getAgentRun: (runId: string) =>
    api.get<AgentRun>(`/chat/agent-runs/${runId}`).then((r) => r.data),
}

export default api
