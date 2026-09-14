import { useState, useEffect } from 'react'
import { BarChart2, AlertTriangle, CheckCircle, Info, Table, TrendingUp, ChevronDown, ChevronRight } from 'lucide-react'
import { useWorkspaceStore } from '../../stores/workspaceStore'
import { datasetApi } from '../../api/client'
import type { DatasetProfile } from '../../types'
import { ProgressBar, Spinner } from '../common'
import { clsx } from 'clsx'

function QualityScore({ score }: { score: number }) {
  const color = score >= 80 ? 'green' : score >= 60 ? 'yellow' : 'red'
  const label = score >= 80 ? 'Good' : score >= 60 ? 'Fair' : 'Poor'
  return (
    <div className="card p-4 mb-3">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-gray-400 font-medium">Data Quality</span>
        <span className={clsx('text-lg font-bold', color === 'green' ? 'text-green-400' : color === 'yellow' ? 'text-yellow-400' : 'text-red-400')}>
          {score}/100
        </span>
      </div>
      <ProgressBar value={score} color={color} />
      <p className={clsx('text-xs mt-1', color === 'green' ? 'text-green-400' : color === 'yellow' ? 'text-yellow-400' : 'text-red-400')}>{label}</p>
    </div>
  )
}

function StatGrid({ profile }: { profile: DatasetProfile }) {
  const s = profile.summary
  const stats = [
    { label: 'Rows', value: s.row_count.toLocaleString() },
    { label: 'Columns', value: s.column_count },
    { label: 'Missing', value: `${s.missing_pct}%` },
    { label: 'Duplicates', value: s.duplicate_rows.toLocaleString() },
    { label: 'Memory', value: s.memory_human },
    { label: 'Numeric', value: profile.column_types.numeric.length },
  ]
  return (
    <div className="grid grid-cols-2 gap-2 mb-3">
      {stats.map(st => (
        <div key={st.label} className="bg-gray-800/60 rounded-lg p-2.5">
          <p className="text-gray-500 text-xs">{st.label}</p>
          <p className="text-white text-sm font-semibold mt-0.5">{st.value}</p>
        </div>
      ))}
    </div>
  )
}

function IssuesList({ issues }: { issues: DatasetProfile['quality']['issues'] }) {
  if (!issues.length) return (
    <div className="flex items-center gap-2 text-green-400 text-xs py-2">
      <CheckCircle size={12} />No major issues detected
    </div>
  )
  const icons = { high: <AlertTriangle size={12} className="text-red-400" />, medium: <AlertTriangle size={12} className="text-yellow-400" />, low: <Info size={12} className="text-blue-400" /> }
  return (
    <div className="space-y-1.5">
      {issues.slice(0, 6).map((issue, i) => (
        <div key={i} className="flex items-start gap-2 text-xs">
          <span className="mt-0.5 flex-shrink-0">{icons[issue.severity]}</span>
          <span className="text-gray-400">{issue.detail}</span>
        </div>
      ))}
      {issues.length > 6 && <p className="text-xs text-gray-600">+{issues.length - 6} more issues</p>}
    </div>
  )
}

function ColumnList({ profile }: { profile: DatasetProfile }) {
  const [expanded, setExpanded] = useState(false)
  const show = expanded ? profile.columns : profile.columns.slice(0, 5)

  return (
    <div>
      <div className="space-y-1">
        {show.map(col => (
          <div key={col.name} className="flex items-center justify-between py-1 border-b border-gray-800/50">
            <div className="flex-1 min-w-0">
              <span className="text-xs text-gray-200 truncate block">{col.name}</span>
              <span className="text-xs text-gray-600 font-mono">{col.dtype}</span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 ml-2">
              {col.missing_pct > 0 && (
                <span className="text-xs text-yellow-500">{col.missing_pct.toFixed(1)}% null</span>
              )}
              {col.is_numeric && col.mean !== undefined && (
                <span className="text-xs text-blue-400">μ={col.mean?.toFixed(2)}</span>
              )}
            </div>
          </div>
        ))}
      </div>
      {profile.columns.length > 5 && (
        <button onClick={() => setExpanded(!expanded)} className="text-xs text-blue-400 hover:text-blue-300 mt-2 flex items-center gap-1">
          {expanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          {expanded ? 'Show less' : `Show all ${profile.columns.length} columns`}
        </button>
      )}
    </div>
  )
}

export default function ContextPanel() {
  const { activeDataset } = useWorkspaceStore()
  const [profile, setProfile] = useState<DatasetProfile | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!activeDataset || activeDataset.status !== 'ready') { setProfile(null); return }
    if (activeDataset.profile) { setProfile(activeDataset.profile); return }
    setLoading(true)
    datasetApi.profile(activeDataset.id)
      .then(setProfile)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [activeDataset?.id])

  if (!activeDataset) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-6 text-center bg-gray-950 border-l border-gray-800">
        <BarChart2 size={32} className="text-gray-700 mb-3" />
        <p className="text-gray-500 text-sm">Select a dataset to see its profile</p>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col bg-gray-950 border-l border-gray-800 overflow-y-auto">
      {/* Header */}
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center gap-2 mb-1">
          <Table size={14} className="text-blue-400" />
          <p className="text-sm font-semibold text-white truncate">{activeDataset.name}</p>
        </div>
        <p className="text-xs text-gray-500">{activeDataset.source_type.toUpperCase()} · v{activeDataset.version}</p>
      </div>

      <div className="p-4 flex-1">
        {loading && (
          <div className="flex items-center gap-2 text-gray-500 text-sm">
            <Spinner size={14} />Profiling dataset...
          </div>
        )}

        {profile && !loading && (
          <div className="space-y-4">
            <QualityScore score={profile.quality.score} />
            <StatGrid profile={profile} />

            <div>
              <p className="text-xs font-medium text-gray-400 mb-2 flex items-center gap-1">
                <AlertTriangle size={11} />Issues
              </p>
              <IssuesList issues={profile.quality.issues} />
            </div>

            <div>
              <p className="text-xs font-medium text-gray-400 mb-2 flex items-center gap-1">
                <TrendingUp size={11} />Column Types
              </p>
              <div className="flex flex-wrap gap-1 mb-2">
                {profile.column_types.numeric.length > 0 && <span className="badge-blue">{profile.column_types.numeric.length} numeric</span>}
                {profile.column_types.categorical.length > 0 && <span className="badge-gray">{profile.column_types.categorical.length} categorical</span>}
                {profile.column_types.datetime.length > 0 && <span className="badge-green">{profile.column_types.datetime.length} datetime</span>}
              </div>
            </div>

            <div>
              <p className="text-xs font-medium text-gray-400 mb-2">Columns</p>
              <ColumnList profile={profile} />
            </div>
          </div>
        )}

        {activeDataset.status === 'processing' && !loading && (
          <div className="flex items-center gap-2 text-yellow-400 text-sm">
            <Spinner size={14} className="text-yellow-400" />Processing dataset...
          </div>
        )}

        {activeDataset.status === 'error' && (
          <div className="text-red-400 text-sm">
            <AlertTriangle size={14} className="inline mr-1" />
            {activeDataset.error_message || 'Processing failed'}
          </div>
        )}
      </div>
    </div>
  )
}
