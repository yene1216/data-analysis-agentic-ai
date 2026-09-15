import { useState } from 'react'
import { Settings, Key, Bell, Shield, Database } from 'lucide-react'
import TopNav from '../components/workspace/TopNav'
import { useAuthStore } from '../stores/authStore'

export default function SettingsPage() {
  const { user } = useAuthStore()
  const [llmProvider, setLlmProvider] = useState('anthropic')

  return (
    <div className="h-screen flex flex-col bg-gray-950">
      <TopNav />
      <div className="flex-1 overflow-y-auto p-6 max-w-2xl mx-auto w-full">
        <h1 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
          <Settings size={20} className="text-blue-400" />
          Settings
        </h1>

        <div className="space-y-4">
          {/* Profile */}
          <div className="card p-5">
            <h2 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <Shield size={14} className="text-blue-400" />
              Profile
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="label">Email</label>
                <div className="input bg-gray-800/50 text-gray-400">
                  {user?.email}
                </div>
              </div>
              <div>
                <label className="label">Role</label>
                <div className="input bg-gray-800/50 text-gray-400 capitalize">
                  {user?.role}
                </div>
              </div>
            </div>
          </div>

          {/* LLM Provider */}
          <div className="card p-5">
            <h2 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <Key size={14} className="text-blue-400" />
              AI Configuration
            </h2>
            <div className="space-y-3">
              <div>
                <label className="label">LLM Provider</label>
                <select
                  className="input"
                  value={llmProvider}
                  onChange={(e) => setLlmProvider(e.target.value)}
                >
                  <option value="anthropic">Anthropic (Claude)</option>
                  <option value="openai">OpenAI (GPT-4)</option>
                </select>
              </div>
              <p className="text-xs text-gray-500">
                LLM provider is configured via environment variables on the
                server.
              </p>
            </div>
          </div>

          {/* Database */}
          <div className="card p-5">
            <h2 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <Database size={14} className="text-blue-400" />
              Data Sources
            </h2>
            <p className="text-sm text-gray-400">
              Connect external databases from the workspace panel. Supports
              PostgreSQL, MySQL, SQLite.
            </p>
          </div>

          {/* About */}
          <div className="card p-5">
            <h2 className="text-sm font-semibold text-white mb-2">About</h2>
            <p className="text-xs text-gray-500">
              DataPlatform AI v1.0.0 — Agentic Data Analysis & Engineering
              Platform
            </p>
            <p className="text-xs text-gray-600 mt-1">
              Built with FastAPI, React, Claude AI
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
