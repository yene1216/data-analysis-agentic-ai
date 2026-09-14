import React from 'react'
import { clsx } from 'clsx'
import { Loader2, AlertCircle, CheckCircle, Info, X } from 'lucide-react'

// ─── Spinner ─────────────────────────────────────────────────────────────────
export const Spinner = ({ size = 16, className = '' }: { size?: number; className?: string }) => (
  <Loader2 size={size} className={clsx('animate-spin', className)} />
)

// ─── Empty State ─────────────────────────────────────────────────────────────
export const EmptyState = ({ icon: Icon, title, subtitle, action }: {
  icon?: React.ComponentType<{ size?: number; className?: string }>;
  title: string; subtitle?: string; action?: React.ReactNode;
}) => (
  <div className="flex flex-col items-center justify-center py-16 px-6 text-center">
    {Icon && <Icon size={40} className="text-gray-600 mb-4" />}
    <p className="text-gray-300 font-medium mb-1">{title}</p>
    {subtitle && <p className="text-gray-500 text-sm mb-4">{subtitle}</p>}
    {action}
  </div>
)

// ─── Alert ───────────────────────────────────────────────────────────────────
type AlertType = 'error' | 'success' | 'info' | 'warning'
const alertStyles: Record<AlertType, string> = {
  error: 'bg-red-900/30 border-red-700 text-red-300',
  success: 'bg-green-900/30 border-green-700 text-green-300',
  info: 'bg-blue-900/30 border-blue-700 text-blue-300',
  warning: 'bg-yellow-900/30 border-yellow-700 text-yellow-300',
}
const AlertIcon = ({ type }: { type: AlertType }) => {
  if (type === 'error') return <AlertCircle size={16} />
  if (type === 'success') return <CheckCircle size={16} />
  return <Info size={16} />
}
export const Alert = ({ type = 'info', message, onClose }: { type?: AlertType; message: string; onClose?: () => void }) => (
  <div className={clsx('flex items-start gap-2 p-3 rounded-lg border text-sm', alertStyles[type])}>
    <AlertIcon type={type} />
    <span className="flex-1">{message}</span>
    {onClose && <button onClick={onClose}><X size={14} /></button>}
  </div>
)

// ─── Modal ───────────────────────────────────────────────────────────────────
export const Modal = ({ open, onClose, title, children, size = 'md' }: {
  open: boolean; onClose: () => void; title: string; children: React.ReactNode; size?: 'sm' | 'md' | 'lg' | 'xl';
}) => {
  if (!open) return null
  const sizes = { sm: 'max-w-sm', md: 'max-w-md', lg: 'max-w-lg', xl: 'max-w-2xl' }
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <div className={clsx('relative card w-full shadow-2xl', sizes[size])}>
        <div className="flex items-center justify-between p-4 border-b border-gray-800">
          <h2 className="font-semibold text-white">{title}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white transition-colors"><X size={18} /></button>
        </div>
        <div className="p-4">{children}</div>
      </div>
    </div>
  )
}

// ─── Badge / Pill ─────────────────────────────────────────────────────────────
export const StatusBadge = ({ status }: { status: string }) => {
  const map: Record<string, string> = {
    ready: 'badge-green', processing: 'badge-yellow', uploading: 'badge-yellow',
    error: 'badge-red', completed: 'badge-green', running: 'badge-blue',
    pending: 'badge-gray', failed: 'badge-red',
  }
  return <span className={map[status] || 'badge-gray'}>{status}</span>
}

// ─── Progress Bar ─────────────────────────────────────────────────────────────
export const ProgressBar = ({ value, max = 100, color = 'blue' }: { value: number; max?: number; color?: string }) => {
  const pct = Math.min(100, (value / max) * 100)
  const colors: Record<string, string> = { blue: 'bg-blue-500', green: 'bg-green-500', red: 'bg-red-500', yellow: 'bg-yellow-500' }
  return (
    <div className="w-full bg-gray-800 rounded-full h-1.5">
      <div className={clsx('h-1.5 rounded-full transition-all', colors[color] || 'bg-blue-500')} style={{ width: `${pct}%` }} />
    </div>
  )
}

// ─── Tooltip ─────────────────────────────────────────────────────────────────
export const Tooltip = ({ children, text }: { children: React.ReactNode; text: string }) => (
  <div className="relative group">
    {children}
    <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-gray-800 text-xs text-white rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-10 transition-opacity">
      {text}
    </div>
  </div>
)

// ─── Section Header ───────────────────────────────────────────────────────────
export const SectionHeader = ({ title, subtitle, action }: { title: string; subtitle?: string; action?: React.ReactNode }) => (
  <div className="flex items-start justify-between mb-4">
    <div>
      <h3 className="font-semibold text-white">{title}</h3>
      {subtitle && <p className="text-gray-500 text-xs mt-0.5">{subtitle}</p>}
    </div>
    {action}
  </div>
)

// ─── Data Table ───────────────────────────────────────────────────────────────
export const DataTable = ({ columns, rows, maxRows = 100 }: {
  columns: string[]; rows: Record<string, unknown>[]; maxRows?: number;
}) => {
  const display = rows.slice(0, maxRows)
  return (
    <div className="overflow-auto rounded-lg border border-gray-800">
      <table className="w-full text-xs">
        <thead>
          <tr className="bg-gray-800/80">
            {columns.map(c => <th key={c} className="px-3 py-2 text-left text-gray-400 font-medium whitespace-nowrap border-b border-gray-700">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {display.map((row, i) => (
            <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
              {columns.map(c => (
                <td key={c} className="px-3 py-1.5 text-gray-300 max-w-xs truncate whitespace-nowrap">
                  {String(row[c] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > maxRows && (
        <div className="px-3 py-2 text-center text-xs text-gray-500 bg-gray-900 border-t border-gray-800">
          Showing {maxRows} of {rows.length} rows
        </div>
      )}
    </div>
  )
}
