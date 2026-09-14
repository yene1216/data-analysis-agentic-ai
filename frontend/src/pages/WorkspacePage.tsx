import { useEffect } from 'react'
import TopNav from '../components/workspace/TopNav'
import DatasetPanel from '../components/datasets/DatasetPanel'
import ChatInterface from '../components/chat/ChatInterface'
import ContextPanel from '../components/workspace/ContextPanel'
import { useWorkspaceStore } from '../stores/workspaceStore'

export default function WorkspacePage() {
  const { loadWorkspaces } = useWorkspaceStore()

  useEffect(() => { loadWorkspaces() }, [])

  return (
    <div className="h-screen flex flex-col bg-gray-950 overflow-hidden">
      <TopNav />
      <div className="flex-1 flex overflow-hidden">
        {/* Left: Dataset Explorer */}
        <div className="w-64 flex-shrink-0 overflow-hidden">
          <DatasetPanel />
        </div>

        {/* Center: Chat */}
        <div className="flex-1 overflow-hidden">
          <ChatInterface />
        </div>

        {/* Right: Context Panel */}
        <div className="w-64 flex-shrink-0 overflow-hidden">
          <ContextPanel />
        </div>
      </div>
    </div>
  )
}
