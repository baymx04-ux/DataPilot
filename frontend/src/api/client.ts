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

const extractDetailMessage = (data: unknown): string | null => {
  if (!data || typeof data !== 'object') return null
  const payload = data as Record<string, unknown>
  if (typeof payload.detail === 'string') return payload.detail
  if (Array.isArray(payload.detail)) {
    const messages = payload.detail
      .map((item) => {
        if (typeof item === 'string') return item
        if (item && typeof item === 'object') {
          const entry = item as Record<string, unknown>
          const msg = typeof entry.msg === 'string' ? entry.msg : null
          if (!msg) return null
          const loc = Array.isArray(entry.loc)
            ? entry.loc.filter((part) => part !== 'body').join('.')
            : ''
          return loc ? `${loc}: ${msg}` : msg
        }
        return null
      })
      .filter((msg): msg is string => msg !== null)
    if (messages.length > 0) return messages.join('; ')
  }
  if (typeof payload.message === 'string') return payload.message
  return null
}

export const extractError = (error: unknown): string => {
  if (error instanceof ApiError) return error.message

  if (axios.isAxiosError(error) || error instanceof AxiosError) {
    if (axios.isCancel(error) || error.code === 'ERR_CANCELED') {
      return 'The request was cancelled.'
    }
    if (
      error.code === 'ECONNABORTED' ||
      error.message.toLowerCase().includes('timeout')
    ) {
      return 'The request timed out. Please try again.'
    }
    if (!error.response) {
      return 'Unable to reach the server. Check your connection and try again.'
    }
    const detailMessage = extractDetailMessage(error.response.data)
    if (detailMessage) return detailMessage
    return error.message || `Request failed with status ${error.response.status}`
  }

  if (error instanceof Error) return error.message
  return 'An unexpected error occurred'
}
