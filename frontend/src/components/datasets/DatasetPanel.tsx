import { useState, useRef } from 'react'
import { Database, Upload, FileText, BarChart2, CheckCircle, AlertCircle, Loader2, ChevronDown, ChevronRight, Eye, X } from 'lucide-react'
import { useWorkspaceStore } from '../../stores/workspaceStore'
import { datasetApi } from '../../api/client'
import type { Dataset } from '../../types'
import { StatusBadge, ProgressBar } from '../common'
import { clsx } from 'clsx'

function formatBytes(b?: number) {
  if (!b) return '—'
  if (b < 1024) return `${b}B`
  if (b < 1048576) return `${(b/1024).toFixed(1)}KB`
  return `${(b/1048576).toFixed(1)}MB`
}

function DatasetCard({ dataset, isActive, onClick }: { dataset: Dataset; isActive: boolean; onClick: () => void }) {
  const [expanded, setExpanded] = useState(false)
  const score = dataset.quality_score
  const scoreColor = !score ? 'gray' : score >= 80 ? 'green' : score >= 60 ? 'yellow' : 'red'

  return (
    <div className={clsx('rounded-lg border transition-all cursor-pointer', isActive ? 'border-blue-500 bg-blue-900/10' : 'border-gray-800 hover:border-gray-700 bg-gray-900/50')} onClick={onClick}>
      <div className="p-3">
        <div className="flex items-start gap-2">
          <FileText size={14} className={clsx('mt-0.5 flex-shrink-0', isActive ? 'text-blue-400' : 'text-gray-500')} />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-200 truncate">{dataset.name}</p>
            <div className="flex items-center gap-2 mt-1">
              <StatusBadge status={dataset.status} />
              {dataset.status === 'ready' && (
                <span className="text-xs text-gray-500">{dataset.row_count?.toLocaleString()} rows · {dataset.column_count} cols</span>
              )}
            </div>
          </div>
          <button onClick={e => { e.stopPropagation(); setExpanded(!expanded) }} className="text-gray-600 hover:text-gray-400">
            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        </div>

        {score !== undefined && score !== null && (
          <div className="mt-2">
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span>Quality Score</span>
              <span className={clsx(scoreColor === 'green' ? 'text-green-400' : scoreColor === 'yellow' ? 'text-yellow-400' : 'text-red-400')}>{score}/100</span>
            </div>
            <ProgressBar value={score} color={scoreColor} />
          </div>
        )}
      </div>

      {expanded && dataset.schema_info && (
        <div className="border-t border-gray-800 p-3 space-y-1">
          <p className="text-xs text-gray-500 font-medium mb-2">Columns ({dataset.column_count})</p>
          {dataset.schema_info.columns.slice(0, 8).map(col => (
            <div key={col.name} className="flex items-center justify-between">
              <span className="text-xs text-gray-300 truncate max-w-24">{col.name}</span>
              <span className="text-xs text-gray-600 font-mono">{col.dtype}</span>
            </div>
          ))}
          {(dataset.schema_info.columns.length > 8) && (
            <p className="text-xs text-gray-600">+{dataset.schema_info.columns.length - 8} more</p>
          )}
          {formatBytes(dataset.file_size_bytes) !== '—' && (
            <p className="text-xs text-gray-600 pt-1">{formatBytes(dataset.file_size_bytes)}</p>
          )}
        </div>
      )}
    </div>
  )
}

function UploadModal({ workspaceId, onClose, onUploaded }: { workspaceId: string; onClose: () => void; onUploaded: (ds: Dataset) => void }) {
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const ref = useRef<HTMLInputElement>(null)

  const handleFile = (f: File) => { setFile(f); setError(null) }
  const handleDrop = (e: React.DragEvent) => { e.preventDefault(); setDragging(false); const f = e.dataTransfer.files[0]; if (f) handleFile(f) }

  const handleUpload = async () => {
    if (!file) return
    setUploading(true); setError(null)
    try {
      const ds = await datasetApi.upload(workspaceId, file)
      onUploaded(ds)
      onClose()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Upload failed')
    } finally { setUploading(false) }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70" onClick={onClose} />
      <div className="relative card w-full max-w-md shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-gray-800">
          <h2 className="font-semibold text-white">Upload Dataset</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><X size={18} /></button>
        </div>
        <div className="p-4 space-y-4">
          <div
            className={clsx('border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer', dragging ? 'border-blue-500 bg-blue-900/20' : 'border-gray-700 hover:border-gray-600')}
            onDragOver={e => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => ref.current?.click()}
          >
            <Upload size={32} className="mx-auto text-gray-600 mb-3" />
            {file ? (
              <div>
                <p className="text-white font-medium">{file.name}</p>
                <p className="text-gray-500 text-sm">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
              </div>
            ) : (
              <div>
                <p className="text-gray-300 font-medium">Drop a file or click to browse</p>
                <p className="text-gray-500 text-sm mt-1">CSV, Excel, JSON, Parquet · Max 500MB</p>
              </div>
            )}
            <input ref={ref} type="file" className="hidden" accept=".csv,.xlsx,.xls,.json,.parquet" onChange={e => e.target.files?.[0] && handleFile(e.target.files[0])} />
          </div>

          {error && <div className="text-red-400 text-sm bg-red-900/20 border border-red-800 rounded-lg p-3">{error}</div>}

          <div className="flex gap-2 justify-end">
            <button onClick={onClose} className="btn-secondary">Cancel</button>
            <button onClick={handleUpload} disabled={!file || uploading} className="btn-primary">
              {uploading ? <><Loader2 size={14} className="animate-spin" />Uploading...</> : <><Upload size={14} />Upload</>}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default function DatasetPanel() {
  const { datasets, activeDataset, setActiveDataset, activeWorkspace, addDataset } = useWorkspaceStore()
  const [showUpload, setShowUpload] = useState(false)

  const handleSelect = async (ds: Dataset) => {
    setActiveDataset(ds)
    // Eagerly fetch full info if needed
    if (!ds.schema_info && ds.status === 'ready') {
      try { const full = await datasetApi.get(ds.id); setActiveDataset(full) } catch { /**/ }
    }
  }

  return (
    <div className="h-full flex flex-col bg-gray-950 border-r border-gray-800">
      {/* Header */}
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Database size={15} className="text-blue-400" />
            <span className="text-sm font-semibold text-white">Datasets</span>
          </div>
          {activeWorkspace && (
            <button onClick={() => setShowUpload(true)} className="btn-primary text-xs py-1 px-2">
              <Upload size={12} />Upload
            </button>
          )}
        </div>
        {activeWorkspace && (
          <div className="text-xs text-gray-500 truncate">{activeWorkspace.name}</div>
        )}
      </div>

      {/* Dataset list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {datasets.length === 0 ? (
          <div className="text-center py-10">
            <BarChart2 size={32} className="mx-auto text-gray-700 mb-3" />
            <p className="text-gray-500 text-sm">No datasets yet</p>
            <p className="text-gray-600 text-xs mt-1">Upload a CSV or Excel file</p>
          </div>
        ) : (
          datasets.map(ds => (
            <DatasetCard key={ds.id} dataset={ds} isActive={activeDataset?.id === ds.id} onClick={() => handleSelect(ds)} />
          ))
        )}
      </div>

      {showUpload && activeWorkspace && (
        <UploadModal
          workspaceId={activeWorkspace.id}
          onClose={() => setShowUpload(false)}
          onUploaded={(ds) => { addDataset(ds); setActiveDataset(ds) }}
        />
      )}
    </div>
  )
}
