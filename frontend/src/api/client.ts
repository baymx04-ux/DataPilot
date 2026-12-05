import axios, { type AxiosInstance, AxiosError } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

// State-changing methods that must carry the CSRF token (double-submit cookie).
const CSRF_PROTECTED_METHODS = new Set(['post', 'put', 'patch', 'delete'])

/** Read a non-HTTP-only cookie by name (used for the `csrf_token` cookie). */
function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null
  const match = document.cookie
    .split('; ')
    .find((row) => row.startsWith(`${name}=`))
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null
}

// Request interceptor: cookies are sent automatically (withCredentials: true),
// and the CSRF token cookie is echoed in the X-CSRF-Token header so the backend
// double-submit check passes on state-changing requests.
api.interceptors.request.use(
  (config) => {
    const method = (config.method ?? 'get').toLowerCase()
    if (CSRF_PROTECTED_METHODS.has(method) && !config.headers.has('X-CSRF-Token')) {
      const csrfToken = readCookie('csrf_token')
      if (csrfToken) {
        config.headers.set('X-CSRF-Token', csrfToken)
      }
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor: normalize errors and handle 401 by redirecting to login.
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      // Redirect to login if not already there
      if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export class ApiError extends Error {
  status?: number
  detail?: string

  constructor(message: string, status?: number, detail?: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export const extractError = (error: unknown): string => {
  if (error instanceof AxiosError) {
    if (error.response?.data && typeof error.response.data === 'object') {
      const data = error.response.data as Record<string, unknown>
      if (typeof data.detail === 'string') return data.detail
    }
    return error.message
  }
  if (error instanceof Error) return error.message
  return 'An unexpected error occurred'
}
