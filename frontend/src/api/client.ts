import axios, { AxiosError } from 'axios'
import toast from 'react-hot-toast'
import { useAuthStore } from '../store/authStore'

const api = axios.create({ baseURL: '/api/v1', timeout: 30_000 })

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) config.headers.Authorization = `Bearer ${token}`
  config.headers['X-Request-ID'] =
    typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : Math.random().toString(36).slice(2)
  return config
})

api.interceptors.response.use(
  r => r,
  (err: AxiosError<{ detail?: string }>) => {
    if (!err.response) {
      toast.error('Network error — backend unreachable')
      return Promise.reject(err)
    }
    const { status } = err.response
    if (status === 401) {
      useAuthStore.getState().logout()
      // Soft redirect; avoid hard reload to keep toaster alive
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.assign('/login')
      }
    } else if (status === 429) {
      toast.error('Rate limit exceeded — slow down.')
    } else if (status >= 500) {
      toast.error('Server error — try again in a moment.')
    }
    return Promise.reject(err)
  },
)

export default api
