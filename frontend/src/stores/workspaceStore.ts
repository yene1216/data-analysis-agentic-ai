import { create } from 'zustand'
import type { Workspace, Dataset, Conversation } from '../types'
import { workspaceApi, datasetApi } from '../api/client'

interface WorkspaceState {
  workspaces: Workspace[]
  activeWorkspace: Workspace | null
  datasets: Dataset[]
  activeDataset: Dataset | null
  conversations: Conversation[]
  activeConversation: Conversation | null
  isLoading: boolean
  setActiveWorkspace: (ws: Workspace) => void
  setActiveDataset: (ds: Dataset | null) => void
  setActiveConversation: (c: Conversation | null) => void
  loadWorkspaces: () => Promise<void>
  loadDatasets: (workspaceId: string) => Promise<void>
  addDataset: (ds: Dataset) => void
  addConversation: (c: Conversation) => void
}

export const useWorkspaceStore = create<WorkspaceState>((set, get) => ({
  workspaces: [],
  activeWorkspace: null,
  datasets: [],
  activeDataset: null,
  conversations: [],
  activeConversation: null,
  isLoading: false,

  setActiveWorkspace: (ws) => set({ activeWorkspace: ws }),
  setActiveDataset: (ds) => set({ activeDataset: ds }),
  setActiveConversation: (c) => set({ activeConversation: c }),

  loadWorkspaces: async () => {
    set({ isLoading: true })
    try {
      const workspaces = await workspaceApi.list()
      set({ workspaces, isLoading: false })
      if (workspaces.length && !get().activeWorkspace) {
        set({ activeWorkspace: workspaces[0] })
        await get().loadDatasets(workspaces[0].id)
      }
    } catch { set({ isLoading: false }) }
  },

  loadDatasets: async (workspaceId) => {
    try {
      const res = await datasetApi.list(workspaceId)
      set({ datasets: res.datasets })
    } catch { /* silent */ }
  },

  addDataset: (ds) => set(s => ({ datasets: [ds, ...s.datasets] })),
  addConversation: (c) => set(s => ({ conversations: [c, ...s.conversations], activeConversation: c })),
}))
