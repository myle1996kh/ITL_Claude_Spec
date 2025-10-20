/**
 * AgentHub chat widget UI component
 */

import { WebSocketClient, WebSocketMessage } from './websocket';
import { StorageManager } from './storage';
import './styles.css';

export interface WidgetConfig {
  apiUrl: string;
  apiKey: string;
  agentConfigId?: string;
  position?: 'bottom-right' | 'bottom-left';
  primaryColor?: string;
  title?: string;
}

export class ChatWidget {
  private config: WidgetConfig;
  private wsClient: WebSocketClient | null = null;
  private storage: StorageManager;
  private container: HTMLElement;
  private messagesContainer: HTMLElement;
  private inputElement: HTMLTextAreaElement;
  private sendButton: HTMLButtonElement;
  private isOpen = false;
  private currentResponse = '';

  constructor(config: WidgetConfig) {
    this.config = {
      position: 'bottom-right',
      primaryColor: '#007bff',
      title: 'Chat with us',
      ...config,
    };

    this.storage = new StorageManager(config.apiKey);
    this.container = this.createWidget();
    this.messagesContainer = this.container.querySelector('.ah-messages')!;
    this.inputElement = this.container.querySelector('.ah-input')!;
    this.sendButton = this.container.querySelector('.ah-send-btn')!;

    this.attachEventListeners();
    this.loadWidgetState();
  }

  private createWidget(): HTMLElement {
    const container = document.createElement('div');
    container.className = `ah-widget ah-widget-${this.config.position}`;
    container.innerHTML = `
      <div class="ah-widget-button">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
        </svg>
      </div>
      <div class="ah-widget-container" style="display: none;">
        <div class="ah-widget-header">
          <div class="ah-header-title">${this.config.title}</div>
          <button class="ah-close-btn" aria-label="Close chat">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
        </div>
        <div class="ah-messages">
          <div class="ah-message ah-message-bot">
            <div class="ah-message-content">Hi! How can I help you today?</div>
          </div>
        </div>
        <div class="ah-widget-input">
          <textarea
            class="ah-input"
            placeholder="Type your message..."
            rows="1"
            aria-label="Chat message"
          ></textarea>
          <button class="ah-send-btn" aria-label="Send message">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="22" y1="2" x2="11" y2="13"></line>
              <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
            </svg>
          </button>
        </div>
        <div class="ah-widget-footer">
          Powered by AgentHub
        </div>
      </div>
    `;

    // Apply custom color
    container.style.setProperty('--ah-primary-color', this.config.primaryColor!);

    document.body.appendChild(container);
    return container;
  }

  private attachEventListeners(): void {
    // Toggle widget
    const button = this.container.querySelector('.ah-widget-button')!;
    button.addEventListener('click', () => this.toggle());

    // Close button
    const closeBtn = this.container.querySelector('.ah-close-btn')!;
    closeBtn.addEventListener('click', () => this.close());

    // Send message
    this.sendButton.addEventListener('click', () => this.sendMessage());

    // Enter to send (Shift+Enter for new line)
    this.inputElement.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.sendMessage();
      }
    });

    // Auto-resize textarea
    this.inputElement.addEventListener('input', () => {
      this.inputElement.style.height = 'auto';
      this.inputElement.style.height = this.inputElement.scrollHeight + 'px';
    });
  }

  private loadWidgetState(): void {
    const wasOpen = this.storage.getWidgetState();
    if (wasOpen) {
      this.open();
    }
  }

  async open(): Promise<void> {
    if (this.isOpen) return;

    this.isOpen = true;
    const widgetContainer = this.container.querySelector('.ah-widget-container') as HTMLElement;
    const button = this.container.querySelector('.ah-widget-button') as HTMLElement;

    widgetContainer.style.display = 'flex';
    button.style.display = 'none';
    this.storage.saveWidgetState(true);

    // Initialize WebSocket connection
    if (!this.wsClient) {
      await this.initializeConnection();
    }
  }

  close(): void {
    if (!this.isOpen) return;

    this.isOpen = false;
    const widgetContainer = this.container.querySelector('.ah-widget-container') as HTMLElement;
    const button = this.container.querySelector('.ah-widget-button') as HTMLElement;

    widgetContainer.style.display = 'none';
    button.style.display = 'flex';
    this.storage.saveWidgetState(false);
  }

  toggle(): void {
    if (this.isOpen) {
      this.close();
    } else {
      this.open();
    }
  }

  private async initializeConnection(): Promise<void> {
    const conversationId = this.storage.getConversationId();

    this.wsClient = new WebSocketClient(
      this.config.apiUrl,
      this.config.apiKey,
      conversationId,
      this.config.agentConfigId
    );

    this.wsClient.onMessage((message) => this.handleWebSocketMessage(message));

    try {
      await this.wsClient.connect();
    } catch (error) {
      console.error('Failed to connect to chat service:', error);
      this.addMessage('Sorry, I am unable to connect right now. Please try again later.', 'bot');
    }
  }

  private handleWebSocketMessage(message: WebSocketMessage): void {
    switch (message.type) {
      case 'conversation_created':
        if (message.conversation_id) {
          this.storage.saveConversationId(message.conversation_id);
        }
        break;

      case 'token':
        if (message.content) {
          this.appendToCurrentResponse(message.content);
        }
        break;

      case 'complete':
        this.finalizeCurrentResponse();
        this.enableInput();
        break;

      case 'error':
        this.finalizeCurrentResponse();
        this.addMessage(`Error: ${message.message || 'Unknown error'}`, 'bot');
        this.enableInput();
        break;
    }
  }

  private sendMessage(): void {
    const content = this.inputElement.value.trim();
    if (!content || !this.wsClient || !this.wsClient.isConnected()) {
      return;
    }

    // Add user message to UI
    this.addMessage(content, 'user');

    // Send to server
    this.wsClient.sendMessage(content);

    // Clear input and disable
    this.inputElement.value = '';
    this.inputElement.style.height = 'auto';
    this.disableInput();

    // Prepare for bot response
    this.currentResponse = '';
    this.createMessageElement('bot', '');
  }

  private addMessage(content: string, role: 'user' | 'bot'): void {
    this.createMessageElement(role, content);
    this.scrollToBottom();
  }

  private createMessageElement(role: 'user' | 'bot', content: string): HTMLElement {
    const messageDiv = document.createElement('div');
    messageDiv.className = `ah-message ah-message-${role}`;

    const contentDiv = document.createElement('div');
    contentDiv.className = 'ah-message-content';
    contentDiv.textContent = content;

    messageDiv.appendChild(contentDiv);
    this.messagesContainer.appendChild(messageDiv);

    return contentDiv;
  }

  private appendToCurrentResponse(token: string): void {
    this.currentResponse += token;
    const lastMessage = this.messagesContainer.lastElementChild?.querySelector('.ah-message-content');
    if (lastMessage) {
      lastMessage.textContent = this.currentResponse;
      this.scrollToBottom();
    }
  }

  private finalizeCurrentResponse(): void {
    this.currentResponse = '';
  }

  private scrollToBottom(): void {
    this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
  }

  private disableInput(): void {
    this.inputElement.disabled = true;
    this.sendButton.disabled = true;
  }

  private enableInput(): void {
    this.inputElement.disabled = false;
    this.sendButton.disabled = false;
    this.inputElement.focus();
  }

  destroy(): void {
    if (this.wsClient) {
      this.wsClient.disconnect();
    }
    this.container.remove();
  }
}
