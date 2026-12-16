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

// Auth endpoints answer 401 for a signed-out visitor by design; those
// responses must not trigger a redirect away from guest pages like /register.
const AUTH_ENDPOINTS = [
  '/api/v1/auth/me',
  '/api/v1/auth/login',
  '/api/v1/auth/register',
  '/api/v1/auth/logout',
]

const GUEST_ROUTES = ['/login', '/register']

// Response interceptor: normalize errors and redirect to login only when an
// authenticated request loses its session.
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401 && typeof window !== 'undefined') {
      const requestUrl = error.config?.url ?? ''
      const isAuthEndpoint = AUTH_ENDPOINTS.some((endpoint) =>
        requestUrl.includes(endpoint)
      )
      const isGuestRoute = GUEST_ROUTES.includes(window.location.pathname)
      if (!isAuthEndpoint && !isGuestRoute) {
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
