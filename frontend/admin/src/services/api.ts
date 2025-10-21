/**
 * API Client for AgentHub Backend
 * Handles all HTTP requests with authentication and error handling
 */

import axios, { AxiosInstance, AxiosError } from 'axios';

// Types
export interface ApiError {
  message: string;
  status?: number;
  detail?: string;
}

// API Client Configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
const API_KEY = import.meta.env.VITE_API_KEY || 'demo_key_12345';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': API_KEY,
      },
      timeout: 30000,
    });

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        const apiError: ApiError = {
          message: error.message,
          status: error.response?.status,
          detail: (error.response?.data as any)?.detail || error.message,
        };
        return Promise.reject(apiError);
      }
    );
  }

  // Generic request methods
  async get<T>(url: string, params?: any): Promise<T> {
    const response = await this.client.get<T>(url, { params });
    return response.data;
  }

  async post<T>(url: string, data?: any): Promise<T> {
    const response = await this.client.post<T>(url, data);
    return response.data;
  }

  async patch<T>(url: string, data?: any): Promise<T> {
    const response = await this.client.patch<T>(url, data);
    return response.data;
  }

  async delete<T>(url: string): Promise<T> {
    const response = await this.client.delete<T>(url);
    return response.data;
  }

  // Agent endpoints
  agents = {
    list: (skip = 0, limit = 100) => this.get('/agents', { skip, limit }),
    get: (id: string) => this.get(`/agents/${id}`),
    create: (data: any) => this.post('/agents', data),
    update: (id: string, data: any) => this.patch(`/agents/${id}`, data),
    delete: (id: string) => this.delete(`/agents/${id}`),
  };

  // Tool endpoints
  tools = {
    list: () => this.get('/tools'),
    get: (id: string) => this.get(`/tools/${id}`),
    getPermissions: () => this.get('/tools/permissions'),
    updatePermission: (toolId: string, data: any) =>
      this.patch(`/tools/permissions/${toolId}`, data),
    deletePermission: (toolId: string) => this.delete(`/tools/permissions/${toolId}`),
  };

  // Conversation endpoints
  conversations = {
    list: (skip = 0, limit = 100) => this.get('/conversations', { skip, limit }),
    get: (id: string) => this.get(`/conversations/${id}`),
    getMessages: (id: string) => this.get(`/conversations/${id}/messages`),
  };

  // Tenant endpoints
  tenant = {
    getCurrent: () => this.get('/tenants/me'),
  };
}

// Export singleton instance
export const api = new ApiClient();
export default api;
