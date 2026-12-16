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
  role: 'user' | 'assistant'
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

export interface AnalysisTable {
  columns: string[]
  rows: string[][]
  truncated: boolean
}

export interface AnalysisChartSpec {
  chart_type: string
  title: string | null
  x_column: string | null
  y_column: string | null
  data: Record<string, string | number | boolean | null>[] | null
}

export interface AnalysisMethodDetails {
  intent: string
  understood_question: string
  assumptions: string[]
  required_columns: string[]
  steps: string[]
  limitations: string[]
}

export interface AnalysisVerification {
  metric_name: string
  primary_value: unknown
  independent_value: unknown
  comparison_status: string
  explanation: string | null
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
  table: AnalysisTable | null
  chart_spec: AnalysisChartSpec | null
  method_details: AnalysisMethodDetails | null
  verification: AnalysisVerification | null
}

export interface ConversationHistoryItem {
  id: string
  dataset_id: string
  dataset_name: string
  title: string | null
  latest_message_preview: string | null
  latest_message_at: string | null
  analysis_status: string | null
  analysis_question: string | null
  created_at: string
  updated_at: string | null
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

  get: async (conversationId: string): Promise<ConversationRead> => {
    const response = await api.get<ConversationRead>(
      `/api/v1/conversations/${conversationId}`
    )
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

export const conversationHistoryApi = {
  list: async (): Promise<ConversationHistoryItem[]> => {
    const response = await api.get<ConversationHistoryItem[]>(
      '/api/v1/conversations/history'
    )
    return response.data
  },
}

export const handleConversationError = (
  error: unknown
): ConversationError => {
  return new ConversationError(extractError(error))
}
