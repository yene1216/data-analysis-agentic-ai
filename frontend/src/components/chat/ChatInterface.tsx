import { useState, useRef, useEffect, useCallback } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  Send,
  Bot,
  User,
  CheckCircle,
  XCircle,
  Loader2,
  ChevronDown,
  Download,
  BarChart2,
  Table,
} from 'lucide-react'
import { useWorkspaceStore } from '../../stores/workspaceStore'
import { chatApi } from '../../api/client'
import type { Message, StreamEvent, ToolStep, Artifact } from '../../types'
import ChartRenderer from '../charts/ChartRenderer'
import { DataTable } from '../common'
import { clsx } from 'clsx'

// ─── Tool Activity Feed ───────────────────────────────────────────────────────

function ToolFeed({ steps }: { steps: ToolStep[] }) {
  const [collapsed, setCollapsed] = useState(false)

  if (!steps.length) return null

  return (
    <div className="rounded-lg border border-gray-800 bg-gray-900/50 overflow-hidden mb-3">
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-400 hover:bg-gray-800/50 transition-colors"
      >
        <Bot size={12} className="text-blue-400" />

        <span className="font-medium text-blue-400">Agent Activity</span>

        <span className="text-gray-600">({steps.length} steps)</span>

        <ChevronDown
          size={12}
          className={clsx(
            'ml-auto transition-transform',
            collapsed && 'rotate-180'
          )}
        />
      </button>

      {!collapsed && (
        <div className="px-3 pb-3 space-y-1 border-t border-gray-800">
          {steps.map((step, i) => (
            <div key={i} className="flex items-center gap-2 py-1">
              {step.status === 'running' && (
                <Loader2
                  size={12}
                  className="animate-spin text-blue-400 flex-shrink-0"
                />
              )}

              {step.status === 'done' && (
                <CheckCircle
                  size={12}
                  className="text-green-400 flex-shrink-0"
                />
              )}

              {step.status === 'error' && (
                <XCircle size={12} className="text-red-400 flex-shrink-0" />
              )}

              <span
                className={clsx(
                  'text-xs font-mono',
                  step.status === 'running'
                    ? 'text-blue-300'
                    : step.status === 'done'
                      ? 'text-gray-300'
                      : 'text-red-300'
                )}
              >
                {step.tool}
              </span>

              {step.elapsed_ms !== undefined && (
                <span className="text-gray-600 text-xs ml-auto">
                  {step.elapsed_ms}ms
                </span>
              )}

              {step.error && (
                <span className="text-red-400 text-xs ml-2 truncate max-w-40">
                  {step.error}
                </span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ─── Artifact Renderer ────────────────────────────────────────────────────────

function ArtifactView({ artifact }: { artifact: Artifact }) {
  const [tab, setTab] = useState<'chart' | 'table'>('chart')

  const isChart = artifact.artifact_type === 'chart'
  const isTable = artifact.artifact_type === 'table'

  const isExport = ['csv', 'excel', 'parquet'].includes(artifact.artifact_type)

  if (isExport) {
    return (
      <div className="flex items-center gap-3 p-3 rounded-lg border border-gray-700 bg-gray-800/50">
        <Download size={16} className="text-blue-400" />

        <div className="flex-1">
          <p className="text-sm text-gray-200">
            {artifact.name || artifact.filename}
          </p>

          <p className="text-xs text-gray-500">
            {artifact.artifact_type.toUpperCase()} export ready
          </p>
        </div>

        {artifact.download_key && (
          <a
            href={`/api/v1/artifacts/download/${artifact.download_key}`}
            download
            className="btn-secondary text-xs py-1 px-2"
          >
            <Download size={12} />
            Download
          </a>
        )}
      </div>
    )
  }

  if (isChart) {
    const hasTableData =
      Array.isArray(artifact.data) && artifact.data.length > 0

    return (
      <div className="rounded-lg border border-gray-700 bg-gray-900 overflow-hidden">
        <div className="flex items-center gap-1 px-3 pt-3 pb-0">
          <button
            onClick={() => setTab('chart')}
            className={clsx(
              'flex items-center gap-1 px-2 py-1 rounded text-xs transition-colors',
              tab === 'chart'
                ? 'bg-gray-700 text-white'
                : 'text-gray-500 hover:text-gray-300'
            )}
          >
            <BarChart2 size={11} />
            Chart
          </button>

          {hasTableData && (
            <button
              onClick={() => setTab('table')}
              className={clsx(
                'flex items-center gap-1 px-2 py-1 rounded text-xs transition-colors',
                tab === 'table'
                  ? 'bg-gray-700 text-white'
                  : 'text-gray-500 hover:text-gray-300'
              )}
            >
              <Table size={11} />
              Data
            </button>
          )}
        </div>

        <div className="p-4">
          {tab === 'chart' ? (
            <ChartRenderer artifact={artifact} height={280} />
          ) : (
            <DataTable
              columns={
                artifact.data &&
                (artifact.data as Record<string, unknown>[]).length > 0
                  ? Object.keys((artifact.data as Record<string, unknown>[])[0])
                  : []
              }
              rows={artifact.data as Record<string, unknown>[]}
            />
          )}
        </div>
      </div>
    )
  }

  if (isTable && Array.isArray(artifact.data) && artifact.data.length > 0) {
    const cols = Object.keys((artifact.data as Record<string, unknown>[])[0])

    return (
      <div className="rounded-lg border border-gray-700 overflow-hidden">
        <DataTable
          columns={cols}
          rows={artifact.data as Record<string, unknown>[]}
        />
      </div>
    )
  }

  return null
}

// ─── Message Bubble ───────────────────────────────────────────────────────────

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user'

  const artifacts: Artifact[] = message.metadata?.artifacts || []

  return (
    <div className={clsx('flex gap-3', isUser && 'flex-row-reverse')}>
      <div
        className={clsx(
          'flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center mt-1',
          isUser ? 'bg-blue-600' : 'bg-gray-700'
        )}
      >
        {isUser ? (
          <User size={14} />
        ) : (
          <Bot size={14} className="text-blue-300" />
        )}
      </div>

      <div
        className={clsx(
          'flex-1 min-w-0 max-w-3xl',
          isUser && 'flex flex-col items-end'
        )}
      >
        {isUser ? (
          <div className="bg-blue-600 text-white rounded-2xl rounded-tr-sm px-4 py-2.5 text-sm leading-relaxed max-w-xl">
            {message.content}
          </div>
        ) : (
          <div className="space-y-3 w-full">
            <div className="prose-dark text-sm leading-relaxed">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>

            {artifacts.map((artifact, i) => (
              <ArtifactView key={i} artifact={artifact} />
            ))}
          </div>
        )}

        <p className="text-xs text-gray-600 mt-1 px-1">
          {new Date(message.created_at).toLocaleTimeString()}
        </p>
      </div>
    </div>
  )
}

// ─── Streaming Message ────────────────────────────────────────────────────────

function StreamingMessage({
  thinking,
  steps,
  text,
  artifacts,
}: {
  thinking: string
  steps: ToolStep[]
  text: string
  artifacts: Artifact[]
}) {
  return (
    <div className="flex gap-3">
      <div className="flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center mt-1 bg-gray-700">
        <Bot size={14} className="text-blue-300" />
      </div>

      <div className="flex-1 min-w-0 max-w-3xl space-y-3">
        {thinking && !text && (
          <div className="flex items-center gap-2 text-sm text-gray-400 sse-thinking">
            <Loader2 size={14} className="animate-spin text-blue-400" />
            {thinking}
          </div>
        )}

        <ToolFeed steps={steps} />

        {text && (
          <div className="prose-dark text-sm leading-relaxed">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
          </div>
        )}

        {artifacts.map((artifact, i) => (
          <ArtifactView key={i} artifact={artifact} />
        ))}
      </div>
    </div>
  )
}

// ─── Main Chat Interface ──────────────────────────────────────────────────────

export default function ChatInterface() {
  const {
    activeWorkspace,
    activeDataset,
    activeConversation,
    addConversation,
  } = useWorkspaceStore()

  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)

  const [streamState, setStreamState] = useState({
    thinking: '',
    steps: [] as ToolStep[],
    text: '',
    artifacts: [] as Artifact[],
  })

  const bottomRef = useRef<HTMLDivElement>(null)

  const inputRef = useRef<HTMLTextAreaElement>(null)

  const scrollBottom = () => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
    })
  }

  useEffect(() => {
    scrollBottom()
  }, [messages, streamState.text])

  // ─── Load messages when conversation changes ───────────────────────────────

  useEffect(() => {
    if (!activeConversation) {
      setMessages([])
      return
    }

    chatApi
      .getMessages(activeConversation.id)
      .then(setMessages)
      .catch(() => {})
  }, [activeConversation?.id])

  // ─── Ensure Conversation ───────────────────────────────────────────────────

  const ensureConversation = useCallback(async () => {
    if (activeConversation) {
      return activeConversation
    }

    if (!activeWorkspace) {
      throw new Error('No workspace selected')
    }

    const conv = await chatApi.createConversation({
      workspace_id: activeWorkspace.id,
      title: input.slice(0, 60),
      active_dataset_id: activeDataset?.id,
    })

    addConversation(conv)

    return conv
  }, [
    activeConversation,
    activeWorkspace,
    activeDataset,
    input,
    addConversation,
  ])

  // ─── Handle Stream Event ──────────────────────────────────────────────────
  //
  // IMPORTANT:
  // conversationId is passed explicitly.
  // This fixes the previous "Cannot find name 'convId'" error.

  const handleStreamEvent = useCallback(
    (event: StreamEvent, conversationId: string) => {
      switch (event.event) {
        case 'thinking': {
          setStreamState((s) => ({
            ...s,
            thinking: event.data?.message || '',
          }))

          break
        }

        case 'tool_start': {
          setStreamState((s) => ({
            ...s,
            thinking: '',
            steps: [
              ...s.steps,
              {
                tool: event.data?.tool || '',
                status: 'running',
              },
            ],
          }))

          break
        }

        case 'tool_end': {
          setStreamState((s) => ({
            ...s,
            steps: s.steps.map((step, index) =>
              index === s.steps.length - 1
                ? {
                    ...step,
                    status: event.data?.success ? 'done' : 'error',
                    elapsed_ms: event.data?.elapsed_ms,
                    error: event.data?.error,
                  }
                : step
            ),
          }))

          break
        }

        case 'done': {
          console.log('DONE SSE EVENT:', event)
          console.log('DONE DATA:', event.data)
          console.log('ARTIFACTS:', event.data?.artifacts)

          const response = event.data?.response || ''

          const finalArtifacts = (event.data?.artifacts || []) as Artifact[]

          setStreamState((s) => ({
            ...s,
            text: response,
            artifacts: finalArtifacts,
            thinking: '',
          }))

          const assistantMsg: Message = {
            id: Date.now().toString() + '_a',
            conversation_id: conversationId,
            role: 'assistant',
            content: response,
            metadata: {
              artifacts: finalArtifacts,
            },
            created_at: new Date().toISOString(),
          }

          setMessages((prev) => [...prev, assistantMsg])

          setTimeout(() => {
            setStreamState({
              thinking: '',
              steps: [],
              text: '',
              artifacts: [],
            })

            setIsStreaming(false)
          }, 200)

          break
        }
        case 'error': {
          setStreamState((s) => ({
            ...s,
            text: `⚠️ Error: ${event.data?.message || 'Unknown error'}`,
            thinking: '',
          }))

          break
        }

        default:
          break
      }
    },
    []
  )

  // ─── Handle Send ──────────────────────────────────────────────────────────

  const handleSend = async () => {
    const msg = input.trim()

    if (!msg || isStreaming) {
      return
    }

    setInput('')

    let conv

    try {
      conv = await ensureConversation()
    } catch {
      alert('Please create or select a workspace first')
      return
    }

    // Optimistic user message
    const tempUserMsg: Message = {
      id: Date.now().toString(),
      conversation_id: conv.id,
      role: 'user',
      content: msg,
      created_at: new Date().toISOString(),
    }

    setMessages((prev) => [...prev, tempUserMsg])

    setIsStreaming(true)

    setStreamState({
      thinking: 'Analyzing your request...',
      steps: [],
      text: '',
      artifacts: [],
    })

    try {
      const token = localStorage.getItem('access_token')

      const res = await fetch(`/api/v1/chat/conversations/${conv.id}/stream`, {
        method: 'POST',

        headers: {
          'Content-Type': 'application/json',

          Authorization: `Bearer ${token}`,
        },

        body: JSON.stringify({
          conversation_id: conv.id,
          message: msg,
          dataset_id: activeDataset?.id,
        }),
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      if (!res.body) {
        throw new Error('No response body')
      }

      const reader = res.body.getReader()

      const decoder = new TextDecoder()

      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()

        if (done) {
          break
        }

        buffer += decoder.decode(value, { stream: true })

        const lines = buffer.split('\n')

        buffer = lines.pop() || ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) {
            continue
          }

          try {
            const event: StreamEvent = JSON.parse(line.slice(6))

            // FIX:
            // Pass conv.id to the event handler.
            handleStreamEvent(event, conv.id)
          } catch {
            // Ignore malformed SSE messages
          }
        }
      }
    } catch (err) {
      setStreamState((s) => ({
        ...s,

        text: `Error: ${err instanceof Error ? err.message : 'Unknown error'}`,

        thinking: '',
      }))

      setIsStreaming(false)
    }
  }

  // ─── Keyboard Handling ───────────────────────────────────────────────────

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  // ─── Suggestions ──────────────────────────────────────────────────────────

  const suggestions = [
    'Profile this dataset and identify quality issues',
    'Show me the top 10 values by count',
    'Find missing values and suggest cleaning steps',
    'Calculate correlations between numeric columns',
    'Create a visualization of the distribution',
  ]

  // ─── Render ───────────────────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full bg-gray-950">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-6">
        {messages.length === 0 && !isStreaming && (
          <div className="flex flex-col items-center justify-center h-full text-center max-w-lg mx-auto">
            <div className="w-16 h-16 rounded-2xl bg-blue-600/20 border border-blue-500/30 flex items-center justify-center mb-6">
              <Bot size={32} className="text-blue-400" />
            </div>

            <h2 className="text-xl font-semibold text-white mb-2">
              AI Data Analyst
            </h2>

            <p className="text-gray-400 text-sm mb-6">
              {activeDataset
                ? `Ready to analyze "${activeDataset.name}". Ask me anything about your data.`
                : 'Upload a dataset or select one from the left panel to get started.'}
            </p>

            {activeDataset && (
              <div className="w-full space-y-2">
                <p className="text-xs text-gray-600 mb-2">Try asking:</p>

                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => setInput(suggestion)}
                    className="w-full text-left px-3 py-2 rounded-lg border border-gray-800 hover:border-gray-700 bg-gray-900 text-sm text-gray-400 hover:text-gray-200 transition-all"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {isStreaming && (
          <StreamingMessage
            thinking={streamState.thinking}
            steps={streamState.steps}
            text={streamState.text}
            artifacts={streamState.artifacts}
          />
        )}

        <div ref={bottomRef} />
      </div>

      {/* Active dataset indicator */}
      {activeDataset && (
        <div className="px-4 py-1.5 border-t border-gray-800 bg-gray-900/50 flex items-center gap-2">
          <div className="w-1.5 h-1.5 rounded-full bg-green-400" />

          <span className="text-xs text-gray-500">
            Active: <span className="text-gray-300">{activeDataset.name}</span>
          </span>

          {activeDataset.row_count && (
            <span className="text-xs text-gray-600">
              · {activeDataset.row_count.toLocaleString()} rows
            </span>
          )}
        </div>
      )}

      {/* Input */}
      <div className="p-4 border-t border-gray-800">
        <div className="flex gap-3 items-end max-w-4xl mx-auto">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                activeDataset
                  ? `Ask about ${activeDataset.name}...`
                  : 'Upload a dataset to start analyzing...'
              }
              disabled={isStreaming || !activeDataset}
              rows={1}
              className="input resize-none min-h-[44px] max-h-32 py-3 pr-12"
              style={{
                height: 'auto',
              }}
              onInput={(e) => {
                const textarea = e.target as HTMLTextAreaElement

                textarea.style.height = 'auto'

                textarea.style.height = textarea.scrollHeight + 'px'
              }}
            />
          </div>

          <button
            onClick={handleSend}
            disabled={!input.trim() || isStreaming || !activeDataset}
            className="btn-primary h-11 px-4 flex-shrink-0"
          >
            {isStreaming ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
          </button>
        </div>

        <p className="text-center text-xs text-gray-700 mt-2">
          Press Enter to send · Shift+Enter for newline
        </p>
      </div>
    </div>
  )
}
