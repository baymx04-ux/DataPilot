/**
 * Analysis API client functions.
 *
 * Provides typed wrappers for the backend analysis endpoints:
 * - GET /api/v1/analysis/{run_id}
 * - GET /api/v1/analysis/{run_id}/code
 * - GET /api/v1/analysis/{run_id}/verification
 *
 * Note: There is currently no POST endpoint to trigger a new analysis run
 * from the frontend. The dev fixtures module (analysisFixtures.ts) provides
 * labelled development data while the real analysis trigger is being wired up.
 */

import { api, extractError } from './client'
import type {
  AnalysisChartSpec,
  AnalysisMethodDetails,
  AnalysisTable,
} from './conversations'

export interface AnalysisRun {
  run_id: string
  conversation_id: string
  status: string
  question: string | null
  answer: string | null
  verification_status: string | null
  error_code: string | null
  error_message: string | null
  attempt_count: number
  started_at: string | null
  completed_at: string | null
  duration_ms: number | null
  created_at: string | null
}

export interface AnalysisRunCode {
  run_id: string
  attempt_number: number
  generated_code: string
  code_hash: string | null
  execution_status: string | null
  exit_code: number | null
  duration_ms: number | null
  created_at: string | null
}

export interface AnalysisRunVerification {
  run_id: string
  metric_name: string | null
  primary_method: string | null
  independent_method: string | null
  primary_value_json: unknown
  independent_value_json: unknown
  comparison_status: string | null
  tolerance_json: Record<string, unknown> | null
  explanation: string | null
  created_at: string | null
}

export type AnalysisVerificationStatus =
  | 'verified'
  | 'mismatch'
  | 'not_applicable'
  | 'unverified'
  | 'verification_error'

/**
 * Display-ready analysis result used by the analysis workspace.
 *
 * Every field is derived from actual backend execution output; nothing is
 * synthesized on the client.
 */
export interface AnalysisResultView {
  question: string
  answer: string
  table: AnalysisTable
  verificationStatus: AnalysisVerificationStatus
  verificationExplanation: string
  verificationMetricName: string | null
  verificationPrimaryValue: unknown
  verificationIndependentValue: unknown
  chartSpec: AnalysisChartSpec | null
  methodDetails: AnalysisMethodDetails | null
}

export class AnalysisError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'AnalysisError'
  }
}

export const analysisApi = {
  getRun: async (runId: string): Promise<AnalysisRun> => {
    const response = await api.get<AnalysisRun>(
      `/api/v1/analysis/${runId}`
    )
    return response.data
  },

  getCode: async (runId: string): Promise<AnalysisRunCode> => {
    const response = await api.get<AnalysisRunCode>(
      `/api/v1/analysis/${runId}/code`
    )
    return response.data
  },

  getVerification: async (runId: string): Promise<AnalysisRunVerification> => {
    const response = await api.get<AnalysisRunVerification>(
      `/api/v1/analysis/${runId}/verification`
    )
    return response.data
  },
}

export const handleAnalysisError = (
  error: unknown
): AnalysisError => {
  return new AnalysisError(extractError(error))
}
