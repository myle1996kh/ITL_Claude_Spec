/**
 * AgentForm Component
 * Form for creating and editing AI agents with LLM configuration
 */

import React, { useState, useEffect } from 'react';
import { useStore, AgentConfig, ToolConfig } from '../stores/useStore';

interface AgentFormProps {
  agent?: AgentConfig | null;
  onSuccess?: () => void;
  onCancel?: () => void;
}

const LLM_PROVIDERS = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'gemini', label: 'Google Gemini' },
  { value: 'anthropic', label: 'Anthropic Claude' },
  { value: 'openrouter', label: 'OpenRouter' },
] as const;

const MEMORY_TYPES = [
  { value: 'buffer', label: 'Buffer (Recent Messages)' },
  { value: 'summary', label: 'Summary (Condensed History)' },
  { value: 'token', label: 'Token Buffer (Token Limit)' },
] as const;

export const AgentForm: React.FC<AgentFormProps> = ({ agent, onSuccess, onCancel }) => {
  const { createAgent, updateAgent, tools, fetchTools } = useStore();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Form state
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    llm_provider: 'openai' as const,
    llm_model: 'gpt-4',
    system_prompt: '',
    temperature: 0.7,
    max_tokens: 2000,
    memory_type: 'buffer',
    max_messages: 10,
    tool_ids: [] as string[],
    is_active: true,
  });

  // Load tools on mount
  useEffect(() => {
    if (tools.length === 0) {
      fetchTools();
    }
  }, [tools.length, fetchTools]);

  // Populate form when editing
  useEffect(() => {
    if (agent) {
      setFormData({
        name: agent.name,
        description: agent.description || '',
        llm_provider: agent.llm_provider,
        llm_model: agent.llm_model,
        system_prompt: agent.system_prompt,
        temperature: agent.temperature,
        max_tokens: agent.max_tokens,
        memory_type: agent.memory_config.type,
        max_messages: agent.memory_config.max_messages,
        tool_ids: agent.tool_ids || [],
        is_active: agent.is_active,
      });
    }
  }, [agent]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    const { name, value, type } = e.target;

    if (type === 'checkbox') {
      const checked = (e.target as HTMLInputElement).checked;
      setFormData((prev) => ({ ...prev, [name]: checked }));
    } else if (type === 'number') {
      setFormData((prev) => ({ ...prev, [name]: parseFloat(value) }));
    } else {
      setFormData((prev) => ({ ...prev, [name]: value }));
    }
  };

  const handleToolToggle = (toolId: string) => {
    setFormData((prev) => ({
      ...prev,
      tool_ids: prev.tool_ids.includes(toolId)
        ? prev.tool_ids.filter((id) => id !== toolId)
        : [...prev.tool_ids, toolId],
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const agentData = {
        name: formData.name,
        description: formData.description || undefined,
        llm_provider: formData.llm_provider,
        llm_model: formData.llm_model,
        system_prompt: formData.system_prompt,
        temperature: formData.temperature,
        max_tokens: formData.max_tokens,
        memory_config: {
          type: formData.memory_type,
          max_messages: formData.max_messages,
        },
        tool_ids: formData.tool_ids,
        is_active: formData.is_active,
      };

      if (agent) {
        await updateAgent(agent.id, agentData);
      } else {
        await createAgent(agentData);
      }

      onSuccess?.();
    } catch (err: any) {
      setError(err.detail || err.message || 'Failed to save agent');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 bg-white p-6 rounded-lg shadow">
      <div className="border-b pb-4">
        <h2 className="text-2xl font-bold text-gray-900">
          {agent ? 'Edit Agent' : 'Create New Agent'}
        </h2>
        <p className="mt-1 text-sm text-gray-600">
          Configure the AI agent's behavior, LLM settings, and available tools.
        </p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      {/* Basic Information */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Basic Information</h3>

        <div>
          <label htmlFor="name" className="block text-sm font-medium text-gray-700">
            Agent Name *
          </label>
          <input
            type="text"
            id="name"
            name="name"
            required
            value={formData.name}
            onChange={handleChange}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            placeholder="e.g., Customer Support Agent"
          />
        </div>

        <div>
          <label htmlFor="description" className="block text-sm font-medium text-gray-700">
            Description
          </label>
          <textarea
            id="description"
            name="description"
            rows={3}
            value={formData.description}
            onChange={handleChange}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            placeholder="Brief description of the agent's purpose"
          />
        </div>

        <div className="flex items-center">
          <input
            type="checkbox"
            id="is_active"
            name="is_active"
            checked={formData.is_active}
            onChange={handleChange}
            className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
          />
          <label htmlFor="is_active" className="ml-2 block text-sm text-gray-900">
            Active (Agent is enabled and can handle requests)
          </label>
        </div>
      </div>

      {/* LLM Configuration */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">LLM Configuration</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="llm_provider" className="block text-sm font-medium text-gray-700">
              LLM Provider *
            </label>
            <select
              id="llm_provider"
              name="llm_provider"
              required
              value={formData.llm_provider}
              onChange={handleChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              {LLM_PROVIDERS.map((provider) => (
                <option key={provider.value} value={provider.value}>
                  {provider.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="llm_model" className="block text-sm font-medium text-gray-700">
              Model Name *
            </label>
            <input
              type="text"
              id="llm_model"
              name="llm_model"
              required
              value={formData.llm_model}
              onChange={handleChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
              placeholder="e.g., gpt-4, gemini-pro"
            />
          </div>
        </div>

        <div>
          <label htmlFor="system_prompt" className="block text-sm font-medium text-gray-700">
            System Prompt *
          </label>
          <textarea
            id="system_prompt"
            name="system_prompt"
            required
            rows={6}
            value={formData.system_prompt}
            onChange={handleChange}
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm font-mono text-xs"
            placeholder="You are a helpful assistant that..."
          />
          <p className="mt-1 text-xs text-gray-500">
            Instructions that define the agent's personality, role, and behavior
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="temperature" className="block text-sm font-medium text-gray-700">
              Temperature: {formData.temperature}
            </label>
            <input
              type="range"
              id="temperature"
              name="temperature"
              min="0"
              max="2"
              step="0.1"
              value={formData.temperature}
              onChange={handleChange}
              className="mt-1 block w-full"
            />
            <p className="mt-1 text-xs text-gray-500">
              Lower = more focused, Higher = more creative
            </p>
          </div>

          <div>
            <label htmlFor="max_tokens" className="block text-sm font-medium text-gray-700">
              Max Tokens
            </label>
            <input
              type="number"
              id="max_tokens"
              name="max_tokens"
              min="100"
              max="8000"
              step="100"
              value={formData.max_tokens}
              onChange={handleChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            />
          </div>
        </div>
      </div>

      {/* Memory Configuration */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Memory Configuration</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="memory_type" className="block text-sm font-medium text-gray-700">
              Memory Type
            </label>
            <select
              id="memory_type"
              name="memory_type"
              value={formData.memory_type}
              onChange={handleChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              {MEMORY_TYPES.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="max_messages" className="block text-sm font-medium text-gray-700">
              Max Messages in Memory
            </label>
            <input
              type="number"
              id="max_messages"
              name="max_messages"
              min="1"
              max="100"
              value={formData.max_messages}
              onChange={handleChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            />
          </div>
        </div>
      </div>

      {/* Tool Selection */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Available Tools</h3>
        <p className="text-sm text-gray-600">
          Select which tools this agent can use during conversations
        </p>

        <div className="space-y-2 max-h-64 overflow-y-auto border rounded-md p-4">
          {tools.filter(t => t.is_active).map((tool) => (
            <div key={tool.id} className="flex items-start">
              <input
                type="checkbox"
                id={`tool-${tool.id}`}
                checked={formData.tool_ids.includes(tool.id)}
                onChange={() => handleToolToggle(tool.id)}
                className="h-4 w-4 mt-1 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor={`tool-${tool.id}`} className="ml-3">
                <span className="block text-sm font-medium text-gray-900">{tool.name}</span>
                <span className="block text-xs text-gray-500">{tool.description}</span>
              </label>
            </div>
          ))}
          {tools.filter(t => t.is_active).length === 0 && (
            <p className="text-sm text-gray-500 text-center py-4">
              No tools available. Create tools in Settings first.
            </p>
          )}
        </div>
      </div>

      {/* Form Actions */}
      <div className="flex justify-end space-x-3 pt-4 border-t">
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
        >
          {loading ? 'Saving...' : agent ? 'Update Agent' : 'Create Agent'}
        </button>
      </div>
    </form>
  );
};

export default AgentForm;
