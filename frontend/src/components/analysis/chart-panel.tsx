/**
 * ChartPanel component.
 *
 * Renders a Plotly chart from a validated chart specification returned by
 * the sandbox. Only static, declarative chart specs are accepted - no
 * executable content. Charts have descriptive titles, axis labels,
 * responsive sizing, and a data table alternative.
 *
 * Chart types supported: bar, line, scatter, pie (per IMPLEMENTATION_PLAN.md
 * Section 12.1). No 3D effects, unnecessary animation, or fabricated data.
 */

import { useMemo } from 'react'
import Plot from 'react-plotly.js'
import { Card } from '../../components/ui/card'

interface ChartDataPoint {
  [key: string]: string | number | boolean | null | undefined
}

interface ChartSpec {
  chart_type: string
  title: string | null
  x_column: string | null
  y_column: string | null
  data: ChartDataPoint[] | null
}

interface ChartPanelProps {
  spec: ChartSpec | null
}

const COLOR_PALETTE = [
  '#167D78', // primary teal
  '#356D9A', // info blue
  '#237A52', // success green
  '#A66A16', // warning amber
  '#B54747', // danger red
  '#59666D', // secondary grey
  '#7B878D', // muted grey
]

function getPlotlyTrace(spec: ChartSpec) {
  const { chart_type, x_column, y_column, data } = spec

  if (!data || data.length === 0) return null

  const xValues = data.map((d) => d[x_column!])
  const yValues = data.map((d) => d[y_column!])

  const baseTrace = {
    x: xValues,
    y: yValues,
    marker: {
      color: COLOR_PALETTE[0],
      line: { color: '#FFFFFF', width: 1 },
    },
    hovertemplate:
      '%{x}: %{y}<extra></extra>',
  }

  switch (chart_type) {
    case 'bar':
      return {
        ...baseTrace,
        type: 'bar',
        name: y_column,
        text: yValues,
        textposition: 'outside',
        textfont: { size: 10, color: '#59666D' },
      }
    case 'line':
      return {
        ...baseTrace,
        type: 'scatter',
        mode: 'lines+markers',
        name: y_column,
        line: { color: COLOR_PALETTE[0], width: 2 },
        marker: { size: 6 },
      }
    case 'scatter':
      return {
        ...baseTrace,
        type: 'scatter',
        mode: 'markers',
        name: y_column,
        marker: {
          size: 8,
          color: COLOR_PALETTE[0],
          line: { color: '#FFFFFF', width: 1 },
        },
      }
    case 'pie':
      return {
        labels: xValues,
        values: yValues.filter((v) => typeof v === 'number'),
        type: 'pie',
        textinfo: 'label+percent',
        hovertemplate: '%{label}: %{value}<extra></extra>',
        marker: {
          colors: COLOR_PALETTE,
          line: { color: '#FFFFFF', width: 1 },
        },
      }
    default:
      return null
  }
}

function getPlotlyLayout(spec: ChartSpec) {
  const { chart_type, title, x_column, y_column } = spec

  return {
    title: {
      text: title ?? '',
      font: { size: 16, color: '#172126', family: 'Inter, sans-serif' },
      x: 0.5,
      xanchor: 'center',
    },
    xaxis:
      chart_type === 'pie'
        ? { visible: false }
        : {
            title: {
              text: x_column || '',
              font: { size: 12, color: '#59666D' },
            },
            tickangle: -45,
            automargin: true,
          },
    yaxis:
      chart_type === 'pie'
        ? { visible: false }
        : {
            title: {
              text: y_column || '',
              font: { size: 12, color: '#59666D' },
            },
            automargin: true,
          },
    margin: { t: 60, b: 80, l: 60, r: 40 },
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: 'Inter, sans-serif', size: 11, color: '#172126' },
    showlegend: chart_type !== 'pie',
    hovermode: 'closest',
    ...(chart_type === 'pie' ? {} : { autosize: true }),
  } as any
}

export function ChartPanel({ spec }: ChartPanelProps) {
  const trace = useMemo(() => {
    if (!spec) return null
    return getPlotlyTrace(spec)
  }, [spec])

  const layout = useMemo(() => {
    if (!spec) return {}
    return getPlotlyLayout(spec)
  }, [spec])

  if (!spec || !trace || !spec.data || spec.data.length === 0) {
    return null
  }

  return (
    <Card className="p-4 mb-6">
      <h3 className="text-sm font-semibold text-text mb-3">
        {spec.title ?? 'Chart'}
      </h3>
      <div
        className="h-[320px] w-full"
        role="img"
        aria-label={`Chart: ${spec.title ?? 'analysis result'}`}
      >
        <Plot
          data={[trace]}
          layout={layout}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={{
            displayModeBar: false,
            responsive: true,
          }}
        />
      </div>

      {/* Data table alternative for accessibility */}
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr>
              {Object.keys(spec.data[0] ?? {}).map((col) => (
                <th
                  key={col}
                  scope="col"
                  className="pb-3 font-medium text-text-muted"
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {spec.data.map((row, rowIdx) => (
              <tr key={rowIdx} className="border-t border-border">
                {Object.values(row).map((cell, cellIdx) => (
                  <td
                    key={cellIdx}
                    className="py-3 text-text max-w-[120px] truncate"
                    title={String(cell ?? '')}
                  >
                    {cell === null || cell === undefined ? '—' : cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
