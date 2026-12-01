import { api, extractError } from './client'

export interface RegisterPayload {
  email: string
  password: string
}

export interface LoginPayload {
  email: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface UserRead {
  id: string
  email: string
  is_active: boolean
}

export const authApi = {
  register: async (payload: RegisterPayload): Promise<TokenResponse> => {
    const response = await api.post<TokenResponse>('/api/v1/auth/register', payload)
    return response.data
  },

  login: async (payload: LoginPayload): Promise<TokenResponse> => {
    const response = await api.post<TokenResponse>('/api/v1/auth/login', payload)
    return response.data
  },

  logout: async (): Promise<void> => {
    await api.post('/api/v1/auth/logout')
  },

  me: async (): Promise<UserRead> => {
    const response = await api.get<UserRead>('/api/v1/auth/me')
    return response.data
  },
}

export class AuthError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'AuthError'
  }
}

export const handleAuthError = (error: unknown): AuthError => {
  return new AuthError(extractError(error))
}
