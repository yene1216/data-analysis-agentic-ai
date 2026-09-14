import {
  BarChart, Bar, LineChart, Line, ScatterChart, Scatter,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  Cell
} from 'recharts'
import type { Artifact } from '../../types'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#f97316', '#84cc16']

interface ChartProps { artifact: Artifact; height?: number }

function BarChartView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as Record<string, unknown>[]
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>
  const yKey = artifact.y_column || Object.keys(data[0]).find(k => typeof data[0][k] === 'number') || ''
  const xKey = artifact.x_column || Object.keys(data[0])[0]
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 60 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey={xKey} tick={{ fill: '#9ca3af', fontSize: 11 }} angle={-30} textAnchor="end" interval={0} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '8px', color: '#f3f4f6' }} />
        <Bar dataKey={yKey} radius={[4, 4, 0, 0]}>
          {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

function LineChartView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as Record<string, unknown>[]
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>
  const xKey = artifact.x_column || Object.keys(data[0])[0]
  const yKeys = artifact.y_column?.split(',').map(s => s.trim()) ||
    Object.keys(data[0]).filter(k => k !== xKey && typeof data[0][k] === 'number')
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey={xKey} tick={{ fill: '#9ca3af', fontSize: 11 }} angle={-30} textAnchor="end" interval={Math.floor(data.length / 8)} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '8px', color: '#f3f4f6' }} />
        <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12 }} />
        {yKeys.map((k, i) => <Line key={k} type="monotone" dataKey={k} stroke={COLORS[i % COLORS.length]} dot={data.length < 50} strokeWidth={2} />)}
      </LineChart>
    </ResponsiveContainer>
  )
}

function ScatterChartView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as Record<string, unknown>[]
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>
  const xKey = artifact.x_column || Object.keys(data[0])[0]
  const yKey = artifact.y_column || Object.keys(data[0])[1]
  const mapped = data.map(d => ({ x: d[xKey], y: d[yKey] }))
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey="x" name={xKey} tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <YAxis dataKey="y" name={yKey} tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '8px', color: '#f3f4f6' }} cursor={{ strokeDasharray: '3 3' }} />
        <Scatter data={mapped} fill="#3b82f6" opacity={0.7} />
      </ScatterChart>
    </ResponsiveContainer>
  )
}

function HistogramView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as { bin_start: number; bin_end: number; count: number }[]
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>
  const display = data.map(d => ({ bin: `${d.bin_start?.toFixed(1)}`, count: d.count }))
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={display} margin={{ top: 5, right: 20, left: 0, bottom: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis dataKey="bin" tick={{ fill: '#9ca3af', fontSize: 10 }} angle={-45} textAnchor="end" interval={Math.floor(data.length / 10)} />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
        <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: '8px', color: '#f3f4f6' }} />
        <Bar dataKey="count" fill="#3b82f6" radius={[2, 2, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

function HeatmapView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as { x: string; y: string; value: number }[]
  const cols = artifact.columns || []
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>

  const getColor = (v: number) => {
    const abs = Math.abs(v)
    if (v > 0) return `rgba(59, 130, 246, ${abs})`
    return `rgba(239, 68, 68, ${abs})`
  }

  return (
    <div className="overflow-auto" style={{ maxHeight: height }}>
      <table className="text-xs border-collapse">
        <thead>
          <tr>
            <th className="p-2 text-gray-500" />
            {cols.map(c => <th key={c} className="p-2 text-gray-400 font-medium text-center whitespace-nowrap max-w-16 truncate">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {cols.map(row => (
            <tr key={row}>
              <td className="p-2 text-gray-400 font-medium whitespace-nowrap">{row}</td>
              {cols.map(col => {
                const cell = data.find(d => d.x === row && d.y === col)
                const v = cell?.value ?? 0
                return (
                  <td key={col} className="p-2 text-center text-gray-200 border border-gray-800/50 text-xs font-mono w-12"
                    style={{ background: getColor(v) }}>
                    {v?.toFixed ? v.toFixed(2) : v}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function BoxPlotView({ artifact, height = 300 }: ChartProps) {
  const data = artifact.data as { column: string; min: number; q1: number; median: number; q3: number; max: number; mean: number }[]
  if (!data?.length) return <div className="text-gray-500 text-sm">No data</div>
  return (
    <div className="space-y-3 py-2" style={{ maxHeight: height, overflowY: 'auto' }}>
      {data.map((d) => {
        const range = d.max - d.min || 1
        const q1Pct = ((d.q1 - d.min) / range) * 100
        const medPct = ((d.median - d.min) / range) * 100
        const q3Pct = ((d.q3 - d.min) / range) * 100
        const iqrWidth = q3Pct - q1Pct
        return (
          <div key={d.column} className="space-y-1">
            <div className="flex justify-between text-xs text-gray-400">
              <span className="font-medium text-gray-300">{d.column}</span>
              <span>min:{d.min?.toFixed(1)} median:{d.median?.toFixed(1)} max:{d.max?.toFixed(1)}</span>
            </div>
            <div className="relative h-6 bg-gray-800 rounded-lg overflow-hidden">
              <div className="absolute top-1/2 -translate-y-1/2 h-0.5 bg-gray-600 w-full" />
              <div
                className="absolute top-1 h-4 bg-blue-500/50 border border-blue-400 rounded"
                style={{ left: `${q1Pct}%`, width: `${iqrWidth}%` }}
              />
              <div
                className="absolute top-1 h-4 w-0.5 bg-white"
                style={{ left: `${medPct}%` }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

export default function ChartRenderer({ artifact, height }: ChartProps) {
  if (!artifact) return null
  const type = artifact.chart_type
  return (
    <div className="w-full">
      {artifact.title && <p className="text-sm font-medium text-gray-300 mb-3">{artifact.title}</p>}
      {type === 'bar' && <BarChartView artifact={artifact} height={height} />}
      {type === 'line' && <LineChartView artifact={artifact} height={height} />}
      {type === 'scatter' && <ScatterChartView artifact={artifact} height={height} />}
      {type === 'histogram' && <HistogramView artifact={artifact} height={height} />}
      {type === 'heatmap' && <HeatmapView artifact={artifact} height={height} />}
      {type === 'boxplot' && <BoxPlotView artifact={artifact} height={height} />}
      {!type && <div className="text-gray-500 text-sm">Unknown chart type</div>}
    </div>
  )
}
