# API Contracts: AgentHub Platform

**Feature**: AgentHub Multi-Tenant AI Agent Platform
**Date**: 2025-10-20
**API Version**: v1
**Base URL**: `https://api.agenthub.example/v1`

## Overview

AgentHub exposes two primary interfaces:
1. **REST API** (`/v1/*`): CRUD operations for tenants, agents, tools, knowledge base
2. **WebSocket** (`/ws/chat/{conversation_id}`): Real-time conversational interface

All requests require authentication via `X-API-Key` header (tenant API key extracted from `tenants.api_key`).

---

## Authentication

**Header**: `X-API-Key: {tenant_api_key}`

**Example**:
```http
GET /v1/agents HTTP/1.1
Host: api.agenthub.example
X-API-Key: ak_live_1234567890abcdef
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid API key
- `403 Forbidden`: API key valid but tenant inactive (`is_active = false`)

---

## REST API Endpoints

### Tenants

#### `GET /v1/tenants/me`
**Description**: Get current tenant information (identified by API key)

**Response** (200 OK):
```json
{
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "name": "Acme Corporation",
    "domain": "acme.com",
    "is_active": true,
    "settings": {
        "max_agents": 10,
        "max_conversations_per_day": 5000
    },
    "created_at": "2025-01-15T10:00:00Z"
}
```

---

### Agents

#### `GET /v1/agents`
**Description**: List all agents for current tenant

**Query Parameters**:
- `is_active` (boolean, optional): Filter by active status

**Response** (200 OK):
```json
{
    "agents": [
        {
            "id": "d4e5f6a7-b8c9-0123-def1-234567890123",
            "name": "AgentDebt",
            "description": "Handles customer debt lookups",
            "llm_provider": "openai",
            "llm_model": "gpt-4o-mini",
            "is_active": true,
            "created_at": "2025-01-15T12:00:00Z"
        }
    ],
    "total": 1
}
```

#### `POST /v1/agents`
**Description**: Create new agent

**Request Body**:
```json
{
    "name": "SupportAgent",
    "description": "Customer support assistant",
    "llm_provider": "openai",
    "llm_model": "gpt-4o-mini",
    "system_prompt": "You are a helpful customer support agent.",
    "temperature": 0.7,
    "max_tokens": 2000,
    "memory_config": {
        "type": "buffer",
        "max_messages": 10
    },
    "tool_ids": ["a7b8c9d0-e1f2-3456-a789-012345678901"]
}
```

**Response** (201 Created):
```json
{
    "id": "e5f6a7b8-c9d0-1234-ef12-345678901234",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "name": "SupportAgent",
    "is_active": true,
    "created_at": "2025-01-16T10:00:00Z"
}
```

#### `GET /v1/agents/{agent_id}`
**Description**: Get agent details

**Response** (200 OK):
```json
{
    "id": "d4e5f6a7-b8c9-0123-def1-234567890123",
    "name": "AgentDebt",
    "system_prompt": "You are a financial assistant...",
    "temperature": 0.7,
    "memory_config": {"type": "buffer", "max_messages": 10},
    "tool_ids": ["a7b8c9d0-e1f2-3456-a789-012345678901"],
    "created_at": "2025-01-15T12:00:00Z"
}
```

#### `PATCH /v1/agents/{agent_id}`
**Description**: Update agent configuration

**Request Body** (partial update):
```json
{
    "system_prompt": "Updated prompt...",
    "temperature": 0.8
}
```

**Response** (200 OK): Updated agent object

#### `DELETE /v1/agents/{agent_id}`
**Description**: Delete agent (soft delete: sets `is_active = false`)

**Response** (204 No Content)

---

### Tools

#### `GET /v1/tools`
**Description**: List all available tools

**Response** (200 OK):
```json
{
    "tools": [
        {
            "id": "a7b8c9d0-e1f2-3456-a789-012345678901",
            "tool_name": "get_debt_by_mst",
            "display_name": "Get Debt by MST",
            "description": "Retrieves customer debt information using MST",
            "input_schema": {
                "type": "object",
                "properties": {
                    "mst": {"type": "string", "description": "Customer tax ID"}
                },
                "required": ["mst"]
            },
            "is_active": true
        }
    ],
    "total": 3
}
```

#### `GET /v1/tools/permissions`
**Description**: Get tenant's tool permissions

**Response** (200 OK):
```json
{
    "permissions": [
        {
            "tool_id": "a7b8c9d0-e1f2-3456-a789-012345678901",
            "tool_name": "get_debt_by_mst",
            "is_enabled": true,
            "rate_limit": 100
        }
    ]
}
```

#### `PATCH /v1/tools/permissions/{tool_id}`
**Description**: Update tool permission for tenant

**Request Body**:
```json
{
    "is_enabled": true,
    "rate_limit": 150
}
```

**Response** (200 OK): Updated permission object

---

### Conversations

#### `GET /v1/conversations`
**Description**: List tenant's conversations

**Query Parameters**:
- `user_id` (UUID, optional): Filter by user
- `is_active` (boolean, optional): Filter by active status
- `limit` (int, default=20): Pagination limit
- `offset` (int, default=0): Pagination offset

**Response** (200 OK):
```json
{
    "conversations": [
        {
            "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
            "user_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
            "agent_id": "d4e5f6a7-b8c9-0123-def1-234567890123",
            "title": "Debt inquiry for MST 0123456789",
            "is_active": true,
            "created_at": "2025-01-16T14:30:00Z",
            "updated_at": "2025-01-16T15:45:00Z"
        }
    ],
    "total": 1,
    "limit": 20,
    "offset": 0
}
```

#### `GET /v1/conversations/{conversation_id}/messages`
**Description**: Get conversation message history

**Query Parameters**:
- `limit` (int, default=50): Number of messages
- `before` (timestamp, optional): Messages before this timestamp

**Response** (200 OK):
```json
{
    "messages": [
        {
            "id": "e5f6a7b8-c9d0-1234-ef12-345678901234",
            "role": "user",
            "content": "What is the outstanding debt for MST 0123456789?",
            "created_at": "2025-01-16T14:30:00Z"
        },
        {
            "id": "f6a7b8c9-d0e1-2345-f123-456789012345",
            "role": "assistant",
            "content": "The outstanding debt for MST 0123456789 is $15,432.50.",
            "tool_calls": [
                {
                    "name": "get_debt_by_mst",
                    "args": {"mst": "0123456789"},
                    "result": {"debt_amount": 15432.50, "currency": "USD"}
                }
            ],
            "created_at": "2025-01-16T14:30:05Z"
        }
    ],
    "total": 2
}
```

---

### Knowledge Base

#### `POST /v1/knowledge/upload`
**Description**: Upload document to knowledge base

**Request**: `multipart/form-data`
- `file`: File upload (PDF, DOCX, TXT)
- `title`: Document title (optional, defaults to filename)
- `metadata`: JSON metadata (optional)

**Response** (201 Created):
```json
{
    "id": "c0d1e2f3-a4b5-6789-c012-345678901234",
    "title": "Debt Collection Policy 2025.pdf",
    "file_type": "pdf",
    "is_indexed": false,
    "created_at": "2025-01-16T09:00:00Z"
}
```

#### `GET /v1/knowledge/documents`
**Description**: List knowledge base documents

**Response** (200 OK):
```json
{
    "documents": [
        {
            "id": "c0d1e2f3-a4b5-6789-c012-345678901234",
            "title": "Debt Collection Policy 2025.pdf",
            "file_type": "pdf",
            "is_indexed": true,
            "created_at": "2025-01-16T09:00:00Z"
        }
    ],
    "total": 1
}
```

#### `DELETE /v1/knowledge/documents/{document_id}`
**Description**: Delete knowledge base document

**Response** (204 No Content)

---

## WebSocket Protocol

### Endpoint: `wss://api.agenthub.example/ws/chat/{conversation_id}`

**Authentication**: Include `X-API-Key` in initial WebSocket handshake headers

### Message Types

#### Client → Server

**1. User Message**
```json
{
    "type": "message",
    "content": "What is the debt for MST 0123456789?",
    "metadata": {
        "user_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
        "session_id": "sess_1234567890abcdef"
    }
}
```

**2. Typing Indicator** (optional)
```json
{
    "type": "typing",
    "is_typing": true
}
```

#### Server → Client

**1. Token (Streaming Response)**
```json
{
    "type": "token",
    "content": "The",
    "delta": 1
}
```

**2. Tool Execution**
```json
{
    "type": "tool_execution",
    "tool_name": "get_debt_by_mst",
    "status": "running"
}
```

**3. Complete Message**
```json
{
    "type": "message_complete",
    "message_id": "f6a7b8c9-d0e1-2345-f123-456789012345",
    "content": "The outstanding debt for MST 0123456789 is $15,432.50.",
    "tool_calls": [
        {
            "name": "get_debt_by_mst",
            "args": {"mst": "0123456789"},
            "result": {"debt_amount": 15432.50}
        }
    ],
    "created_at": "2025-01-16T14:30:05Z"
}
```

**4. Error**
```json
{
    "type": "error",
    "code": "TOOL_EXECUTION_FAILED",
    "message": "Failed to execute tool: Rate limit exceeded",
    "details": {
        "tool_name": "get_debt_by_mst",
        "rate_limit": 100
    }
}
```

---

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `INVALID_API_KEY` | 401 | API key missing or invalid |
| `TENANT_INACTIVE` | 403 | Tenant account is deactivated |
| `RESOURCE_NOT_FOUND` | 404 | Requested resource doesn't exist |
| `VALIDATION_ERROR` | 422 | Request body validation failed |
| `RATE_LIMIT_EXCEEDED` | 429 | Tool or API rate limit exceeded |
| `TOOL_EXECUTION_FAILED` | 500 | Tool execution error |
| `LLM_PROVIDER_ERROR` | 502 | LLM provider API error |

---

## Rate Limiting

**Global API Rate Limit**: 1000 requests/minute per tenant
**Tool Rate Limits**: Configurable per tool in `tenant_tool_permissions.rate_limit`

**Rate Limit Headers**:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1705419600
```

---

## Pagination

All list endpoints support pagination:
- `limit` (default: 20, max: 100)
- `offset` (default: 0)

**Response includes**:
```json
{
    "items": [...],
    "total": 150,
    "limit": 20,
    "offset": 40
}
```

---

## Next Steps

1. **Generate OpenAPI YAML**: Convert this specification to OpenAPI 3.1 format
2. **API Client Generation**: Use OpenAPI to generate TypeScript client for frontend
3. **Contract Testing**: Implement Pact/Dredd tests validating API compliance

API contracts ready for implementation (Phase 2 - Backend Development).
