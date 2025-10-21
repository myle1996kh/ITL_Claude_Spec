/**
 * Zustand Store for AgentHub Admin Dashboard
 * Manages agents, tools, permissions, and UI state
 */

import { create } from 'zustand';
import { api } from '../services/api';

// Types
export interface AgentConfig {
  id: string;
  tenant_id: string;
  name: string;
  description?: string;
  llm_provider: 'openai' | 'gemini' | 'openrouter' | 'google' | 'anthropic';
  llm_model: string;
  system_prompt: string;
  temperature: number;
  max_tokens: number;
  memory_config: {
    type: string;
    max_messages: number;
  };
  tool_ids: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ToolConfig {
  id: string;
  name: string;
  description: string;
  tool_type: string;
  input_schema: Record<string, any>;
  config: Record<string, any>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ToolPermission {
  id: string;
  tenant_id: string;
  tool_id: string;
  is_enabled: boolean;
  rate_limit?: number;
  created_at: string;
}

export interface Tenant {
  id: string;
  name: string;
  domain?: string;
  api_key: string;
  is_active: boolean;
  settings: Record<string, any>;
  created_at: string;
  updated_at: string;
}

interface StoreState {
  // Agents
  agents: AgentConfig[];
  currentAgent: AgentConfig | null;
  agentsLoading: boolean;
  agentsError: string | null;

  // Tools
  tools: ToolConfig[];
  toolPermissions: ToolPermission[];
  toolsLoading: boolean;
  toolsError: string | null;

  // Tenant
  tenant: Tenant | null;
  tenantLoading: boolean;
  tenantError: string | null;

  // UI State
  sidebarOpen: boolean;
  selectedAgentId: string | null;

  // Actions - Agents
  fetchAgents: () => Promise<void>;
  fetchAgent: (id: string) => Promise<void>;
  createAgent: (data: Partial<AgentConfig>) => Promise<void>;
  updateAgent: (id: string, data: Partial<AgentConfig>) => Promise<void>;
  deleteAgent: (id: string) => Promise<void>;
  setCurrentAgent: (agent: AgentConfig | null) => void;
  setSelectedAgentId: (id: string | null) => void;

  // Actions - Tools
  fetchTools: () => Promise<void>;
  fetchToolPermissions: () => Promise<void>;
  updateToolPermission: (toolId: string, data: Partial<ToolPermission>) => Promise<void>;
  deleteToolPermission: (toolId: string) => Promise<void>;

  // Actions - Tenant
  fetchTenant: () => Promise<void>;

  // Actions - UI
  toggleSidebar: () => void;
}

export const useStore = create<StoreState>((set, get) => ({
  // Initial State - Agents
  agents: [],
  currentAgent: null,
  agentsLoading: false,
  agentsError: null,

  // Initial State - Tools
  tools: [],
  toolPermissions: [],
  toolsLoading: false,
  toolsError: null,

  // Initial State - Tenant
  tenant: null,
  tenantLoading: false,
  tenantError: null,

  // Initial State - UI
  sidebarOpen: true,
  selectedAgentId: null,

  // Agents Actions
  fetchAgents: async () => {
    set({ agentsLoading: true, agentsError: null });
    try {
      const data = await api.agents.list();
      set({ agents: data as AgentConfig[], agentsLoading: false });
    } catch (error: any) {
      set({ agentsError: error.detail || error.message, agentsLoading: false });
    }
  },

  fetchAgent: async (id: string) => {
    set({ agentsLoading: true, agentsError: null });
    try {
      const data = await api.agents.get(id);
      set({ currentAgent: data as AgentConfig, agentsLoading: false });
    } catch (error: any) {
      set({ agentsError: error.detail || error.message, agentsLoading: false });
    }
  },

  createAgent: async (agentData: Partial<AgentConfig>) => {
    set({ agentsLoading: true, agentsError: null });
    try {
      const newAgent = await api.agents.create(agentData);
      set((state) => ({
        agents: [...state.agents, newAgent as AgentConfig],
        agentsLoading: false,
      }));
    } catch (error: any) {
      set({ agentsError: error.detail || error.message, agentsLoading: false });
      throw error;
    }
  },

  updateAgent: async (id: string, agentData: Partial<AgentConfig>) => {
    set({ agentsLoading: true, agentsError: null });
    try {
      const updatedAgent = await api.agents.update(id, agentData);
      set((state) => ({
        agents: state.agents.map((a) => (a.id === id ? (updatedAgent as AgentConfig) : a)),
        currentAgent: state.currentAgent?.id === id ? (updatedAgent as AgentConfig) : state.currentAgent,
        agentsLoading: false,
      }));
    } catch (error: any) {
      set({ agentsError: error.detail || error.message, agentsLoading: false });
      throw error;
    }
  },

  deleteAgent: async (id: string) => {
    set({ agentsLoading: true, agentsError: null });
    try {
      await api.agents.delete(id);
      set((state) => ({
        agents: state.agents.filter((a) => a.id !== id),
        currentAgent: state.currentAgent?.id === id ? null : state.currentAgent,
        selectedAgentId: state.selectedAgentId === id ? null : state.selectedAgentId,
        agentsLoading: false,
      }));
    } catch (error: any) {
      set({ agentsError: error.detail || error.message, agentsLoading: false });
      throw error;
    }
  },

  setCurrentAgent: (agent: AgentConfig | null) => {
    set({ currentAgent: agent });
  },

  setSelectedAgentId: (id: string | null) => {
    set({ selectedAgentId: id });
  },

  // Tools Actions
  fetchTools: async () => {
    set({ toolsLoading: true, toolsError: null });
    try {
      const data = await api.tools.list();
      set({ tools: data as ToolConfig[], toolsLoading: false });
    } catch (error: any) {
      set({ toolsError: error.detail || error.message, toolsLoading: false });
    }
  },

  fetchToolPermissions: async () => {
    set({ toolsLoading: true, toolsError: null });
    try {
      const data = await api.tools.getPermissions();
      set({ toolPermissions: data as ToolPermission[], toolsLoading: false });
    } catch (error: any) {
      set({ toolsError: error.detail || error.message, toolsLoading: false });
    }
  },

  updateToolPermission: async (toolId: string, permissionData: Partial<ToolPermission>) => {
    set({ toolsLoading: true, toolsError: null });
    try {
      const updated = await api.tools.updatePermission(toolId, permissionData);
      set((state) => ({
        toolPermissions: state.toolPermissions.map((p) =>
          p.tool_id === toolId ? (updated as ToolPermission) : p
        ),
        toolsLoading: false,
      }));
    } catch (error: any) {
      set({ toolsError: error.detail || error.message, toolsLoading: false });
      throw error;
    }
  },

  deleteToolPermission: async (toolId: string) => {
    set({ toolsLoading: true, toolsError: null });
    try {
      await api.tools.deletePermission(toolId);
      set((state) => ({
        toolPermissions: state.toolPermissions.filter((p) => p.tool_id !== toolId),
        toolsLoading: false,
      }));
    } catch (error: any) {
      set({ toolsError: error.detail || error.message, toolsLoading: false });
      throw error;
    }
  },

  // Tenant Actions
  fetchTenant: async () => {
    set({ tenantLoading: true, tenantError: null });
    try {
      const data = await api.tenant.getCurrent();
      set({ tenant: data as Tenant, tenantLoading: false });
    } catch (error: any) {
      set({ tenantError: error.detail || error.message, tenantLoading: false });
    }
  },

  // UI Actions
  toggleSidebar: () => {
    set((state) => ({ sidebarOpen: !state.sidebarOpen }));
  },
}));

export default useStore;
