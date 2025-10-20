/**
 * AgentHub Widget Entry Point
 *
 * Usage:
 * <script src="https://your-domain.com/widget/embed.js"
 *         data-api-key="your_api_key"
 *         data-api-url="https://api.your-domain.com"
 *         data-agent-config-id="optional_agent_id"
 *         data-position="bottom-right"
 *         data-primary-color="#007bff"
 *         data-title="Chat with us">
 * </script>
 */

import { ChatWidget, WidgetConfig } from './widget';

// Auto-initialize from script tag attributes
function autoInit(): void {
  const script = document.currentScript as HTMLScriptElement;
  if (!script) {
    console.error('AgentHub Widget: Could not find script tag');
    return;
  }

  const config: WidgetConfig = {
    apiUrl: script.dataset.apiUrl || window.location.origin,
    apiKey: script.dataset.apiKey || '',
    agentConfigId: script.dataset.agentConfigId,
    position: (script.dataset.position as any) || 'bottom-right',
    primaryColor: script.dataset.primaryColor,
    title: script.dataset.title,
  };

  if (!config.apiKey) {
    console.error('AgentHub Widget: data-api-key attribute is required');
    return;
  }

  // Initialize widget when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      new ChatWidget(config);
    });
  } else {
    new ChatWidget(config);
  }
}

// Export for manual initialization
export { ChatWidget, WidgetConfig };

// Auto-initialize if script tag is present
if (typeof document !== 'undefined' && document.currentScript) {
  autoInit();
}

// Global API for manual control
declare global {
  interface Window {
    AgentHubWidget: {
      init: (config: WidgetConfig) => ChatWidget;
      ChatWidget: typeof ChatWidget;
    };
  }
}

if (typeof window !== 'undefined') {
  window.AgentHubWidget = {
    init: (config: WidgetConfig) => new ChatWidget(config),
    ChatWidget,
  };
}
