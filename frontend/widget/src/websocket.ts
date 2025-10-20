/**
 * WebSocket client for real-time chat communication
 */

export type MessageType = 'token' | 'complete' | 'error' | 'conversation_created';

export interface WebSocketMessage {
  type: MessageType;
  content?: string;
  conversation_id?: string;
  message_id?: string;
  message?: string;
}

export type MessageHandler = (message: WebSocketMessage) => void;

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private apiUrl: string;
  private apiKey: string;
  private conversationId: string | null;
  private agentConfigId: string | null;
  private messageHandlers: MessageHandler[] = [];
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 3;
  private reconnectDelay = 1000;

  constructor(
    apiUrl: string,
    apiKey: string,
    conversationId: string | null = null,
    agentConfigId: string | null = null
  ) {
    this.apiUrl = apiUrl;
    this.apiKey = apiKey;
    this.conversationId = conversationId;
    this.agentConfigId = agentConfigId;
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      // Build WebSocket URL
      const wsUrl = this.buildWebSocketUrl();

      try {
        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.reconnectAttempts = 0;
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            this.handleMessage(message);
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error);
          }
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          reject(error);
        };

        this.ws.onclose = () => {
          console.log('WebSocket closed');
          this.attemptReconnect();
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  private buildWebSocketUrl(): string {
    // Convert HTTP(S) URL to WS(S)
    const wsProtocol = this.apiUrl.startsWith('https') ? 'wss' : 'ws';
    const baseUrl = this.apiUrl.replace(/^https?:\/\//, '');

    const params = new URLSearchParams();
    params.append('api_key', this.apiKey);
    if (this.conversationId) {
      params.append('conversation_id', this.conversationId);
    }
    if (this.agentConfigId) {
      params.append('agent_config_id', this.agentConfigId);
    }

    return `${wsProtocol}://${baseUrl}/v1/ws/chat?${params.toString()}`;
  }

  private handleMessage(message: WebSocketMessage): void {
    // Update conversation ID if received
    if (message.type === 'conversation_created' && message.conversation_id) {
      this.conversationId = message.conversation_id;
    }

    // Notify all handlers
    this.messageHandlers.forEach((handler) => handler(message));
  }

  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('Max reconnect attempts reached');
      return;
    }

    this.reconnectAttempts++;
    const delay = this.reconnectDelay * this.reconnectAttempts;

    console.log(`Attempting reconnect in ${delay}ms...`);
    setTimeout(() => {
      this.connect().catch((error) => {
        console.error('Reconnect failed:', error);
      });
    }, delay);
  }

  sendMessage(content: string): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.error('WebSocket is not connected');
      return;
    }

    const message = {
      type: 'message',
      content,
    };

    this.ws.send(JSON.stringify(message));
  }

  onMessage(handler: MessageHandler): void {
    this.messageHandlers.push(handler);
  }

  getConversationId(): string | null {
    return this.conversationId;
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }
}
