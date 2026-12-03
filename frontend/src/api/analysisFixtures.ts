/**
 * Development-only analysis fixtures.
 *
 * This module is a SEPARATE DATA LAYER used only while the real analysis
 * API (Prompt 24 — POST /api/v1/conversations/{id}/messages,
 * GET /api/v1/analysis/{run_id}, etc.) is not yet implemented.
 *
 * It is clearly labelled so it is never mistaken for real backend data.
 * All functions return simulated results with obvious development-only
 * markers. Do not use this module in production or treat its output as
 * verified analysis.
 *
 * @see IMPLEMENTATION_PLAN.md Section 7.4 (Analysis API — not yet built)
 * @see PROMPTS.md Prompt 16 (use labelled development fixtures)
 */

export const DEV_FIXTURE_BANNER =
  'Development fixture — analysis API not yet implemented'

export interface DevAnalysisResult {
  /** Always true so callers can distinguish fixtures from real results. */
  devFixture: boolean
  /** The question that produced this result. */
  question: string
  /** Plain-language answer composed from fixture data (not a real calculation). */
  answer: string
  /** Bounded table of fixture data for display only. */
  table: {
    columns: string[]
    rows: string[][]
  }
  /** Verification status — deliberately NOT 'verified' since no real verification ran. */
  verificationStatus:
    | 'verified'
    | 'mismatch'
    | 'not_applicable'
    | 'unverified'
    | 'verification_error'
  /** Human-readable explanation of the verification status. */
  verificationExplanation: string
  /** Optional chart specification for development testing only. */
  chartSpec?: {
    chart_type: string
    title: string
    x_column: string | null
    y_column: string | null
    data: Record<string, string | number | null>[]
  } | null
  /** Optional method details for development testing only. */
  methodDetails?: {
    intent: string
    understoodQuestion: string
    assumptions: string[]
    limitations: string[]
    steps: string[]
    requiredColumns: string[]
  } | null
}

/**
 * Returns a labelled development fixture for any question.
 *
 * This does not call any model, execute any code, or perform any analysis.
 * It returns static, obviously-fixture data so the frontend workspace can be
 * built and tested before the real analysis API exists.
 */
export function devAnalysisResult(question: string): DevAnalysisResult {
  const lower = question.toLowerCase()

  // Chart fixture for visualization questions
  const hasChartRequest =
    lower.includes('chart') ||
    lower.includes('graph') ||
    lower.includes('plot') ||
    lower.includes('visualize') ||
    lower.includes('bar') ||
    lower.includes('line') ||
    lower.includes('scatter') ||
    lower.includes('pie')

  const base: DevAnalysisResult = {
    devFixture: true,
    question,
    answer:
      'This is a development fixture. No analysis was performed. The real analysis ' +
      'API (POST /api/v1/conversations/{conversation_id}/messages followed by ' +
      'GET /api/v1/analysis/{run_id}) is not yet implemented (Prompt 24).',
    table: {
      columns: ['Metric', 'Value', 'Source'],
      rows: [
        ['Row count', '—', 'dev fixture'],
        ['Column count', '—', 'dev fixture'],
        ['Total', '—', 'dev fixture'],
      ],
    },
    verificationStatus: 'not_applicable',
    verificationExplanation:
      'No real calculation ran, so no independent verification was possible. ' +
      'This status will come from the backend verification service once the ' +
      'analysis API is implemented.',
  }

  if (hasChartRequest) {
    return {
      ...base,
      chartSpec: {
        chart_type: 'bar',
        title: 'Sample Chart (Dev Fixture)',
        x_column: 'Category',
        y_column: 'Value',
        data: [
          { Category: 'A', Value: 100 },
          { Category: 'B', Value: 75 },
          { Category: 'C', Value: 50 },
        ],
      },
      methodDetails: {
        intent: 'visualization_request',
        understoodQuestion: question,
        assumptions: [
          'The dataset contains categorical and numeric columns suitable for charting.',
        ],
        limitations: [
          'This is development fixture data, not a real analysis result.',
        ],
        steps: [
          'Identify chart-worthy columns from the dataset schema.',
          'Aggregate values by category.',
          'Render a bar chart with the aggregated data.',
        ],
        requiredColumns: ['Category', 'Value'],
      },
    }
  }

  return base
}
