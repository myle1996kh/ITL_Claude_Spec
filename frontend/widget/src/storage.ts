/**
 * LocalStorage manager for conversation persistence
 */

const STORAGE_PREFIX = 'agenthub_';

export interface StoredConversation {
  conversationId: string;
  timestamp: number;
}

export class StorageManager {
  private apiKey: string;

  constructor(apiKey: string) {
    this.apiKey = apiKey;
  }

  private getKey(key: string): string {
    // Namespace by API key to support multiple tenants on same domain
    return `${STORAGE_PREFIX}${this.apiKey}_${key}`;
  }

  saveConversationId(conversationId: string): void {
    const data: StoredConversation = {
      conversationId,
      timestamp: Date.now(),
    };
    try {
      localStorage.setItem(
        this.getKey('conversation'),
        JSON.stringify(data)
      );
    } catch (error) {
      console.error('Failed to save conversation to localStorage:', error);
    }
  }

  getConversationId(): string | null {
    try {
      const data = localStorage.getItem(this.getKey('conversation'));
      if (!data) return null;

      const parsed: StoredConversation = JSON.parse(data);

      // Expire after 24 hours
      const maxAge = 24 * 60 * 60 * 1000;
      if (Date.now() - parsed.timestamp > maxAge) {
        this.clearConversation();
        return null;
      }

      return parsed.conversationId;
    } catch (error) {
      console.error('Failed to load conversation from localStorage:', error);
      return null;
    }
  }

  clearConversation(): void {
    try {
      localStorage.removeItem(this.getKey('conversation'));
    } catch (error) {
      console.error('Failed to clear conversation from localStorage:', error);
    }
  }

  saveWidgetState(isOpen: boolean): void {
    try {
      localStorage.setItem(this.getKey('widget_open'), String(isOpen));
    } catch (error) {
      console.error('Failed to save widget state:', error);
    }
  }

  getWidgetState(): boolean {
    try {
      const state = localStorage.getItem(this.getKey('widget_open'));
      return state === 'true';
    } catch (error) {
      return false;
    }
  }
}
