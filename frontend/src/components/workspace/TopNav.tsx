import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Database, Plus, Settings, LogOut, ChevronDown, BarChart2, MessageSquare } from 'lucide-react'
import { useAuthStore } from '../../stores/authStore'
import { useWorkspaceStore } from '../../stores/workspaceStore'
import { workspaceApi } from '../../api/client'
import { Modal } from '../common'

function WorkspaceSwitcher() {
  const { workspaces, activeWorkspace, setActiveWorkspace, loadDatasets } = useWorkspaceStore()
  const [open, setOpen] = useState(false)
  const [showCreate, setShowCreate] = useState(false)
  const [newName, setNewName] = useState('')
  const [newDesc, setNewDesc] = useState('')
  const [creating, setCreating] = useState(false)

  const handleCreate = async () => {
    if (!newName.trim()) return
    setCreating(true)
    try {
      const ws = await workspaceApi.create({ name: newName.trim(), description: newDesc.trim() || undefined })
      useWorkspaceStore.setState(s => ({ workspaces: [ws, ...s.workspaces], activeWorkspace: ws }))
      await loadDatasets(ws.id)
      setShowCreate(false); setNewName(''); setNewDesc('')
    } finally { setCreating(false) }
  }

  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)} className="flex items-center gap-2 px-3 py-1.5 rounded-lg hover:bg-gray-800 transition-colors text-sm">
        <Database size={14} className="text-blue-400" />
        <span className="text-gray-200 font-medium max-w-32 truncate">{activeWorkspace?.name || 'Select Workspace'}</span>
        <ChevronDown size={12} className="text-gray-500" />
      </button>
      {open && (
        <div className="absolute top-full left-0 mt-1 w-56 bg-gray-900 border border-gray-700 rounded-xl shadow-2xl z-50 overflow-hidden">
          <div className="p-2">
            {workspaces.map(ws => (
              <button key={ws.id} onClick={() => { setActiveWorkspace(ws); loadDatasets(ws.id); setOpen(false) }}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${activeWorkspace?.id === ws.id ? 'bg-blue-600 text-white' : 'text-gray-300 hover:bg-gray-800'}`}>
                {ws.name}
              </button>
            ))}
            <button onClick={() => { setShowCreate(true); setOpen(false) }}
              className="w-full text-left px-3 py-2 rounded-lg text-sm text-blue-400 hover:bg-gray-800 flex items-center gap-2 mt-1 border-t border-gray-800 pt-2">
              <Plus size={14} />New Workspace
            </button>
          </div>
        </div>
      )}
      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="New Workspace">
        <div className="space-y-3">
          <div><label className="label">Name *</label><input className="input" value={newName} onChange={e => setNewName(e.target.value)} placeholder="My Analytics Workspace" /></div>
          <div><label className="label">Description</label><input className="input" value={newDesc} onChange={e => setNewDesc(e.target.value)} placeholder="Optional description" /></div>
          <div className="flex gap-2 justify-end pt-2">
            <button onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleCreate} disabled={!newName.trim() || creating} className="btn-primary">
              {creating ? 'Creating...' : 'Create'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

export default function TopNav() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  return (
    <header className="h-12 border-b border-gray-800 bg-gray-950 flex items-center px-4 gap-4 flex-shrink-0 z-40">
      {/* Logo */}
      <Link to="/" className="flex items-center gap-2 mr-2">
        <div className="w-7 h-7 rounded-lg bg-blue-600 flex items-center justify-center">
          <BarChart2 size={16} className="text-white" />
        </div>
        <span className="font-bold text-white text-sm hidden sm:block">DataPlatform<span className="text-blue-400"> AI</span></span>
      </Link>

      <WorkspaceSwitcher />

      <div className="flex items-center gap-1 ml-auto">
        <Link to="/" className="btn-ghost text-xs py-1.5 px-2">
          <MessageSquare size={13} />Chat
        </Link>
        <Link to="/settings" className="btn-ghost text-xs py-1.5 px-2">
          <Settings size={13} />
        </Link>
        <div className="flex items-center gap-2 ml-2 pl-2 border-l border-gray-800">
          <div className="w-6 h-6 rounded-full bg-blue-600 flex items-center justify-center text-xs font-medium text-white">
            {user?.email?.[0]?.toUpperCase() || 'U'}
          </div>
          <button onClick={() => { logout(); navigate('/login') }} className="btn-ghost text-xs py-1.5 px-2 text-gray-500">
            <LogOut size={13} />
          </button>
        </div>
      </div>
    </header>
  )
}
