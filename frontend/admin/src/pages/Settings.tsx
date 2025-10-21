/**
 * Settings Page
 * Tenant settings and tool permission management
 */

import React, { useEffect, useState } from 'react';
import { useStore } from '../stores/useStore';
import ToolManager from '../components/ToolManager';

type SettingsTab = 'general' | 'tools' | 'api';

export const Settings: React.FC = () => {
  const { tenant, fetchTenant, tenantLoading } = useStore();
  const [activeTab, setActiveTab] = useState<SettingsTab>('general');
  const [copiedApiKey, setCopiedApiKey] = useState(false);

  useEffect(() => {
    fetchTenant();
  }, [fetchTenant]);

  const handleCopyApiKey = () => {
    if (tenant?.api_key) {
      navigator.clipboard.writeText(tenant.api_key);
      setCopiedApiKey(true);
      setTimeout(() => setCopiedApiKey(false), 2000);
    }
  };

  const tabs = [
    { id: 'general' as const, name: 'General', icon: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z' },
    { id: 'tools' as const, name: 'Tools', icon: 'M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z' },
    { id: 'api' as const, name: 'API', icon: 'M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z' },
  ];

  if (tenantLoading && !tenant) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading settings...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage your tenant configuration, tools, and API access
        </p>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-8">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } group inline-flex items-center py-4 px-1 border-b-2 font-medium text-sm`}
            >
              <svg
                className={`${
                  activeTab === tab.id ? 'text-blue-500' : 'text-gray-400 group-hover:text-gray-500'
                } -ml-0.5 mr-2 h-5 w-5`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={tab.icon} />
              </svg>
              {tab.name}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div className="mt-6">
        {activeTab === 'general' && (
          <div className="bg-white shadow rounded-lg">
            <div className="px-6 py-5 border-b border-gray-200">
              <h3 className="text-lg leading-6 font-medium text-gray-900">Tenant Information</h3>
              <p className="mt-1 text-sm text-gray-500">
                Your tenant details and account information
              </p>
            </div>
            <div className="px-6 py-5 space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700">Tenant ID</label>
                <div className="mt-1 text-sm text-gray-900 font-mono bg-gray-50 px-3 py-2 rounded">
                  {tenant?.id || 'N/A'}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Tenant Name</label>
                <div className="mt-1 text-sm text-gray-900">
                  {tenant?.name || 'N/A'}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Domain</label>
                <div className="mt-1 text-sm text-gray-900">
                  {tenant?.domain || 'Not configured'}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Status</label>
                <div className="mt-1">
                  <span
                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      tenant?.is_active
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}
                  >
                    {tenant?.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Created At</label>
                <div className="mt-1 text-sm text-gray-900">
                  {tenant?.created_at ? new Date(tenant.created_at).toLocaleString() : 'N/A'}
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'tools' && <ToolManager />}

        {activeTab === 'api' && (
          <div className="space-y-6">
            <div className="bg-white shadow rounded-lg">
              <div className="px-6 py-5 border-b border-gray-200">
                <h3 className="text-lg leading-6 font-medium text-gray-900">API Configuration</h3>
                <p className="mt-1 text-sm text-gray-500">
                  API credentials for integrating with AgentHub
                </p>
              </div>
              <div className="px-6 py-5 space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700">API Key</label>
                  <div className="mt-1 flex items-center space-x-2">
                    <div className="flex-1 text-sm text-gray-900 font-mono bg-gray-50 px-3 py-2 rounded">
                      {tenant?.api_key ? '••••••••••••••••' + tenant.api_key.slice(-8) : 'N/A'}
                    </div>
                    <button
                      onClick={handleCopyApiKey}
                      className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                    >
                      {copiedApiKey ? (
                        <>
                          <svg className="mr-1.5 h-4 w-4 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                          </svg>
                          Copied
                        </>
                      ) : (
                        <>
                          <svg className="mr-1.5 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                          </svg>
                          Copy
                        </>
                      )}
                    </button>
                  </div>
                  <p className="mt-2 text-sm text-gray-500">
                    Use this API key to authenticate requests to the AgentHub API
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">API Base URL</label>
                  <div className="mt-1 text-sm text-gray-900 font-mono bg-gray-50 px-3 py-2 rounded">
                    {import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'}
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
              <h4 className="text-sm font-medium text-blue-900 mb-3">Quick Start</h4>
              <div className="space-y-3 text-sm text-blue-800">
                <p>Use the following code to integrate the chat widget into your website:</p>
                <pre className="bg-white border border-blue-200 rounded p-3 overflow-x-auto text-xs">
{`<script src="https://yourdomain.com/widget.js"></script>
<script>
  AgentHubWidget.init({
    apiKey: '${tenant?.api_key || 'YOUR_API_KEY'}',
    agentId: 'YOUR_AGENT_ID'
  });
</script>`}
                </pre>
                <p className="text-xs">
                  Replace <code className="bg-blue-100 px-1 py-0.5 rounded">YOUR_AGENT_ID</code> with the ID of the agent you want to use.
                </p>
              </div>
            </div>

            <div className="bg-white shadow rounded-lg">
              <div className="px-6 py-5 border-b border-gray-200">
                <h3 className="text-lg leading-6 font-medium text-gray-900">API Documentation</h3>
              </div>
              <div className="px-6 py-5">
                <p className="text-sm text-gray-600 mb-4">
                  Access the interactive API documentation to explore all available endpoints:
                </p>
                <a
                  href={`${import.meta.env.VITE_API_BASE_URL?.replace('/api/v1', '') || 'http://localhost:8000'}/docs`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  Open API Documentation
                  <svg className="ml-2 -mr-1 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Settings;
