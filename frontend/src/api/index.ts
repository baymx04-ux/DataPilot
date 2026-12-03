export { api, ApiError, extractError } from './client'
export {
  authApi,
  type RegisterPayload,
  type LoginPayload,
  type TokenResponse,
  type UserRead,
  AuthError,
  handleAuthError,
} from './auth'
export {
  datasetsApi,
  type DatasetUploadResponse,
  type DatasetListItem,
  type DatasetListResponse,
  type DatasetDetail,
  type DatasetPreviewResponse,
  type DatasetProfileResponse,
  DatasetError,
  handleDatasetError,
} from './datasets'
export {
  conversationsApi,
  conversationHistoryApi,
  type ConversationCreate,
  type ConversationRead,
  type ConversationHistoryItem,
  type MessageCreate,
  type MessageRead,
  type AnalysisRunResult,
  ConversationError,
  handleConversationError,
} from './conversations'
export {
  analysisApi,
  type AnalysisRun,
  type AnalysisRunCode,
  type AnalysisRunVerification,
  AnalysisError,
  handleAnalysisError,
} from './analysis'
export {
  devAnalysisResult,
  type DevAnalysisResult,
  DEV_FIXTURE_BANNER,
} from './analysisFixtures'
