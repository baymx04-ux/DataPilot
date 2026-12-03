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

export interface AnalysisRunResult {
  run_id: string
  status: string
  answer: string | null
  verification_status: string | null
  error_message: string | null
  attempt_count: number
  conversation_id: string
  assistant_message_id: string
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

  analyze: async (
    conversationId: string,
    payload: MessageCreate
  ): Promise<AnalysisRunResult> => {
    const response = await api.post<AnalysisRunResult>(
      `/api/v1/conversations/${conversationId}/analyze`,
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
