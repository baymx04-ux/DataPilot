import { api, extractError } from './client'

export interface ConversationCreate {
  dataset_id: string
  title?: string
}

export interface ConversationRead {
  id: string
  dataset_id: string
  title: string | null
  created_at: string
  updated_at: string | null
}

export interface MessageCreate {
  role: string
  content: string
}

export interface MessageRead {
  id: string
  conversation_id: string
  role: string
  content: string
  metadata_json: Record<string, unknown> | null
  created_at: string
}

export class ConversationError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ConversationError'
  }
}

export const conversationsApi = {
  create: async (payload: ConversationCreate): Promise<ConversationRead> => {
    const response = await api.post<ConversationRead>(
      '/api/v1/conversations',
      payload
    )
    return response.data
  },

  list: async (): Promise<ConversationRead[]> => {
    const response = await api.get<ConversationRead[]>('/api/v1/conversations')
    return response.data
  },

  getMessages: async (
    conversationId: string
  ): Promise<MessageRead[]> => {
    const response = await api.get<MessageRead[]>(
      `/api/v1/conversations/${conversationId}/messages`
    )
    return response.data
  },

  addMessage: async (
    conversationId: string,
    payload: MessageCreate
  ): Promise<MessageRead> => {
    const response = await api.post<MessageRead>(
      `/api/v1/conversations/${conversationId}/messages`,
      payload
    )
    return response.data
  },
}

export const handleConversationError = (
  error: unknown
): ConversationError => {
  return new ConversationError(extractError(error))
}
