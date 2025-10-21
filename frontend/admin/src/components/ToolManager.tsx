/**
 * ToolManager Component
 * Manages tool permissions and rate limits for the tenant
 */

import React, { useEffect, useState } from 'react';
import { useStore } from '../stores/useStore';

export const ToolManager: React.FC = () => {
  const { tools, toolPermissions, fetchTools, fetchToolPermissions, updateToolPermission, deleteToolPermission } = useStore();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editingTool, setEditingTool] = useState<string | null>(null);
  const [rateLimitInput, setRateLimitInput] = useState<{ [key: string]: number }>({});

  // Load tools and permissions on mount
  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      try {
        await Promise.all([fetchTools(), fetchToolPermissions()]);
      } catch (err: any) {
        setError(err.detail || err.message || 'Failed to load tools');
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, [fetchTools, fetchToolPermissions]);

  // Initialize rate limit inputs from permissions
  useEffect(() => {
    const limits: { [key: string]: number } = {};
    toolPermissions.forEach((perm) => {
      limits[perm.tool_id] = perm.rate_limit || 60;
    });
    setRateLimitInput(limits);
  }, [toolPermissions]);

  const getPermission = (toolId: string) => {
    return toolPermissions.find((p) => p.tool_id === toolId);
  };

  const handleToggleEnabled = async (toolId: string) => {
    const permission = getPermission(toolId);

    try {
      if (permission) {
        if (permission.is_enabled) {
          // Disable by deleting permission
          await deleteToolPermission(toolId);
        } else {
          // Re-enable
          await updateToolPermission(toolId, { is_enabled: true });
        }
      } else {
        // Create new permission (enabled by default)
        await updateToolPermission(toolId, {
          is_enabled: true,
          rate_limit: 60,
        });
      }
    } catch (err: any) {
      setError(err.detail || err.message || 'Failed to update permission');
    }
  };

  const handleUpdateRateLimit = async (toolId: string) => {
    const rateLimit = rateLimitInput[toolId] || 60;

    try {
      await updateToolPermission(toolId, { rate_limit: rateLimit });
      setEditingTool(null);
      setError(null);
    } catch (err: any) {
      setError(err.detail || err.message || 'Failed to update rate limit');
    }
  };

  const handleRateLimitChange = (toolId: string, value: string) => {
    const numValue = parseInt(value, 10);
    if (!isNaN(numValue) && numValue > 0) {
      setRateLimitInput((prev) => ({ ...prev, [toolId]: numValue }));
    }
  };

  if (loading && tools.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading tools...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="border-b pb-4">
        <h2 className="text-2xl font-bold text-gray-900">Tool Management</h2>
        <p className="mt-1 text-sm text-gray-600">
          Configure which tools are available for your agents and set rate limits.
        </p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}

      <div className="bg-white shadow overflow-hidden sm:rounded-lg">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tool Name
              </th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Description
              </th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Type
              </th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Rate Limit
              </th>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {tools.map((tool) => {
              const permission = getPermission(tool.id);
              const isEnabled = permission?.is_enabled ?? false;
              const isEditing = editingTool === tool.id;

              return (
                <tr key={tool.id} className={!tool.is_active ? 'opacity-50' : ''}>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-medium text-gray-900">{tool.name}</div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="text-sm text-gray-500 max-w-md">{tool.description}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">
                      {tool.tool_type}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {isEditing ? (
                      <div className="flex items-center space-x-2">
                        <input
                          type="number"
                          min="1"
                          value={rateLimitInput[tool.id] || 60}
                          onChange={(e) => handleRateLimitChange(tool.id, e.target.value)}
                          className="w-20 rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
                        />
                        <span className="text-xs text-gray-500">/min</span>
                      </div>
                    ) : (
                      <div className="text-sm text-gray-900">
                        {permission ? `${permission.rate_limit || 60} /min` : 'Not set'}
                      </div>
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <button
                        onClick={() => handleToggleEnabled(tool.id)}
                        disabled={!tool.is_active}
                        className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 ${
                          isEnabled ? 'bg-blue-600' : 'bg-gray-200'
                        } ${!tool.is_active ? 'opacity-50 cursor-not-allowed' : ''}`}
                      >
                        <span
                          className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                            isEnabled ? 'translate-x-5' : 'translate-x-0'
                          }`}
                        />
                      </button>
                      <span className="ml-3 text-sm">
                        <span className={`font-medium ${isEnabled ? 'text-green-700' : 'text-gray-500'}`}>
                          {isEnabled ? 'Enabled' : 'Disabled'}
                        </span>
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    {isEditing ? (
                      <div className="flex justify-end space-x-2">
                        <button
                          onClick={() => handleUpdateRateLimit(tool.id)}
                          className="text-blue-600 hover:text-blue-900"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingTool(null)}
                          className="text-gray-600 hover:text-gray-900"
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <button
                        onClick={() => setEditingTool(tool.id)}
                        disabled={!permission || !isEnabled}
                        className="text-blue-600 hover:text-blue-900 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        Edit Limit
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        {tools.length === 0 && (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"
              />
            </svg>
            <h3 className="mt-2 text-sm font-medium text-gray-900">No tools available</h3>
            <p className="mt-1 text-sm text-gray-500">
              Tools are configured at the system level. Contact your administrator.
            </p>
          </div>
        )}
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="flex">
          <div className="flex-shrink-0">
            <svg className="h-5 w-5 text-blue-400" viewBox="0 0 20 20" fill="currentColor">
              <path
                fillRule="evenodd"
                d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                clipRule="evenodd"
              />
            </svg>
          </div>
          <div className="ml-3 flex-1">
            <h3 className="text-sm font-medium text-blue-800">About Tool Permissions</h3>
            <div className="mt-2 text-sm text-blue-700">
              <ul className="list-disc list-inside space-y-1">
                <li>Tools must be enabled here before agents can use them</li>
                <li>Rate limits apply per minute across all agents</li>
                <li>Disabled tools will not appear in agent configurations</li>
                <li>System tools (inactive) cannot be enabled from this interface</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ToolManager;
