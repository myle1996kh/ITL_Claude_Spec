# Data Model: AgentHub Database Schema

**Feature**: AgentHub Multi-Tenant AI Agent Platform
**Date**: 2025-10-20
**Database**: PostgreSQL 15+
**ORM**: SQLAlchemy 2.0 (async)

## Overview

AgentHub uses a **normalized relational schema** with 10 core tables enforcing multi-tenant isolation via `tenant_id` foreign keys. All tables use UUID primary keys (`gen_random_uuid()`) and include `created_at`/`updated_at` timestamps for audit trails. JSONB fields provide flexible configuration storage while maintaining query performance through GIN indexes.

### Design Principles

1. **Tenant Isolation**: All tenant-scoped tables include `tenant_id UUID FK` with mandatory NOT NULL constraint
2. **UUID Primary Keys**: Universally unique identifiers prevent ID collision across distributed systems
3. **Timestamps**: `created_at` (immutable), `updated_at` (auto-updated on modification)
4. **JSONB Configuration**: Flexible schema for agent settings, tool configs, and metadata
5. **Cascading Deletes**: `ON DELETE CASCADE` for tenant removal (cleanup all related data)

---

## Entity Relationship Diagram (ERD)

```
TENANTS (1) ──< (M) USERS
TENANTS (1) ──< (M) AGENT_CONFIGS
TENANTS (1) ──< (M) TENANT_LLM_CONFIGS
TENANTS (1) ──< (M) KNOWLEDGE_DOCUMENTS
TENANTS (1) ──< (M) TENANT_TOOL_PERMISSIONS

USERS (1) ──< (M) CONVERSATIONS
AGENT_CONFIGS (1) ──< (M) CONVERSATIONS
CONVERSATIONS (1) ──< (M) MESSAGES
CONVERSATIONS (1) ──< (M) FILE_UPLOADS

TOOL_CONFIGS (1) ──< (M) TENANT_TOOL_PERMISSIONS
```

---

## Table Specifications

### 1. tenants

**Purpose**: Root table for multi-tenant architecture; each tenant represents an organization using AgentHub.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Tenant unique identifier |
| `name` | VARCHAR(255) | NOT NULL | Organization name |
| `domain` | VARCHAR(255) | UNIQUE, NULLABLE | Custom domain for widget embedding |
| `api_key` | VARCHAR(255) | UNIQUE, NOT NULL | Authentication key for API/widget |
| `is_active` | BOOLEAN | DEFAULT TRUE | Tenant active status (soft delete) |
| `settings` | JSONB | DEFAULT '{}' | Tenant-level configuration (max_agents, rate_limits) |
| `created_at` | TIMESTAMP | DEFAULT now() | Record creation timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last modification timestamp |

**Indexes**:
- `idx_tenants_api_key` ON `api_key` (B-tree, unique lookups)
- `idx_tenants_is_active` ON `is_active` (filter active tenants)

**Validation Rules**:
- `api_key` must be unique and non-empty (validated at application layer)
- `settings` JSON schema: `{"max_agents": int, "max_conversations_per_day": int, "allowed_domains": [str]}`

**Example Data**:
```json
{
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "name": "Acme Corporation",
    "domain": "acme.com",
    "api_key": "ak_live_1234567890abcdef",
    "is_active": true,
    "settings": {
        "max_agents": 10,
        "max_conversations_per_day": 5000,
        "allowed_domains": ["acme.com", "www.acme.com"]
    },
    "created_at": "2025-01-15T10:00:00Z",
    "updated_at": "2025-01-15T10:00:00Z"
}
```

---

### 2. users

**Purpose**: End users interacting with agents via widget (session-based, optional email tracking).

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | User unique identifier |
| `tenant_id` | UUID | FK(tenants.id) ON DELETE CASCADE, NOT NULL | Owning tenant |
| `session_id` | VARCHAR(255) | NULLABLE | Browser session identifier (from widget localStorage) |
| `email` | VARCHAR(255) | NULLABLE | User email (optional, for logged-in users) |
| `metadata` | JSONB | DEFAULT '{}' | Custom user attributes (name, preferences, location) |
| `created_at` | TIMESTAMP | DEFAULT now() | First interaction timestamp |
| `last_seen` | TIMESTAMP | DEFAULT now() | Most recent activity timestamp |

**Indexes**:
- `idx_users_tenant_id` ON `tenant_id` (multi-tenant filtering)
- `idx_users_session_id` ON `session_id` (session lookup)
- `idx_users_email` ON `email` (optional, for email-based user search)

**Validation Rules**:
- `session_id` or `email` must be present (at least one identifier required)
- `metadata` JSON schema: `{"name": str, "location": str, "preferences": {}}` (flexible)

**Example Data**:
```json
{
    "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "session_id": "sess_1234567890abcdef",
    "email": "customer@example.com",
    "metadata": {
        "name": "John Doe",
        "location": "San Francisco, CA",
        "preferences": {"language": "en", "theme": "light"}
    },
    "created_at": "2025-01-16T14:30:00Z",
    "last_seen": "2025-01-16T15:45:00Z"
}
```

---

### 3. conversations

**Purpose**: Chat sessions between users and agents; groups messages into logical conversations.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Conversation unique identifier |
| `user_id` | UUID | FK(users.id) ON DELETE CASCADE, NOT NULL | User participant |
| `agent_id` | UUID | FK(agent_configs.id) ON DELETE SET NULL, NULLABLE | Agent participant (null if agent deleted) |
| `title` | VARCHAR(255) | NULLABLE | Conversation title (auto-generated or user-provided) |
| `is_active` | BOOLEAN | DEFAULT TRUE | Active/archived status |
| `created_at` | TIMESTAMP | DEFAULT now() | Conversation start timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last message timestamp |

**Indexes**:
- `idx_conversations_user_id` ON `user_id` (user's conversation history)
- `idx_conversations_agent_id` ON `agent_id` (agent usage analytics)
- `idx_conversations_is_active` ON `is_active` (filter active conversations)

**Validation Rules**:
- `title` auto-generated from first user message if not provided
- `is_active = false` triggers archival (e.g., after 30 days of inactivity)

**Example Data**:
```json
{
    "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "user_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
    "agent_id": "d4e5f6a7-b8c9-0123-def1-234567890123",
    "title": "Debt inquiry for MST 0123456789",
    "is_active": true,
    "created_at": "2025-01-16T14:30:00Z",
    "updated_at": "2025-01-16T15:45:00Z"
}
```

---

### 4. messages

**Purpose**: Individual messages within conversations (user input, agent responses, system messages).

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Message unique identifier |
| `conversation_id` | UUID | FK(conversations.id) ON DELETE CASCADE, NOT NULL | Parent conversation |
| `role` | VARCHAR(20) | CHECK IN ('user', 'assistant', 'system'), NOT NULL | Message author role |
| `content` | TEXT | NOT NULL | Message text content |
| `tool_calls` | JSONB | NULLABLE | Tool invocations (function name, args, result) |
| `tool_call_id` | VARCHAR(255) | NULLABLE | LangChain tool execution trace ID |
| `metadata` | JSONB | DEFAULT '{}' | Additional data (tokens used, latency, model) |
| `created_at` | TIMESTAMP | DEFAULT now() | Message sent timestamp |

**Indexes**:
- `idx_messages_conversation_id` ON `conversation_id` (fetch conversation history)
- `idx_messages_created_at` ON `created_at` (chronological ordering)

**Validation Rules**:
- `role` must be one of: `user` (human), `assistant` (agent), `system` (platform notifications)
- `tool_calls` JSON schema: `[{"name": str, "args": {}, "result": any}]`

**Example Data**:
```json
{
    "id": "e5f6a7b8-c9d0-1234-ef12-345678901234",
    "conversation_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "role": "user",
    "content": "What is the outstanding debt for MST 0123456789?",
    "tool_calls": null,
    "tool_call_id": null,
    "metadata": {},
    "created_at": "2025-01-16T14:30:00Z"
},
{
    "id": "f6a7b8c9-d0e1-2345-f123-456789012345",
    "conversation_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "role": "assistant",
    "content": "The outstanding debt for MST 0123456789 is $15,432.50.",
    "tool_calls": [
        {
            "name": "get_debt_by_mst",
            "args": {"mst": "0123456789"},
            "result": {"debt_amount": 15432.50, "currency": "USD"}
        }
    ],
    "tool_call_id": "call_abc123",
    "metadata": {"llm_model": "gpt-4o-mini", "tokens": 125, "latency_ms": 1250},
    "created_at": "2025-01-16T14:30:05Z"
}
```

---

### 5. agent_configs

**Purpose**: Agent definitions with LLM configuration, system prompt, memory settings, and enabled tools.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Agent unique identifier |
| `tenant_id` | UUID | FK(tenants.id) ON DELETE CASCADE, NOT NULL | Owning tenant |
| `name` | VARCHAR(255) | NOT NULL | Agent display name |
| `description` | TEXT | NULLABLE | Agent purpose and capabilities |
| `llm_provider` | VARCHAR(50) | CHECK IN ('openai', 'gemini', 'openrouter'), NOT NULL | LLM provider |
| `llm_model` | VARCHAR(100) | NOT NULL | Model identifier (e.g., 'gpt-4o-mini', 'gemini-1.5-pro') |
| `system_prompt` | TEXT | NOT NULL | Agent persona and instructions |
| `temperature` | FLOAT | CHECK >= 0.0 AND <= 2.0, DEFAULT 0.7 | LLM sampling temperature |
| `max_tokens` | INTEGER | CHECK > 0, DEFAULT 2000 | Maximum response length |
| `memory_config` | JSONB | DEFAULT '{"type": "buffer", "max_messages": 10}' | Memory strategy configuration |
| `tool_ids` | JSONB | DEFAULT '[]' | Array of enabled tool IDs |
| `is_active` | BOOLEAN | DEFAULT TRUE | Agent enabled/disabled |
| `created_at` | TIMESTAMP | DEFAULT now() | Record creation timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last modification timestamp |

**Indexes**:
- `idx_agent_configs_tenant_id` ON `tenant_id` (multi-tenant filtering)
- `idx_agent_configs_is_active` ON `is_active` (filter active agents)

**Validation Rules**:
- `memory_config` JSON schema: `{"type": "buffer|window|summary", "max_messages": int, "summary_interval": int}`
- `tool_ids` JSON schema: `["<tool_id_1>", "<tool_id_2>"]` (array of UUIDs)

**Example Data** (AgentDebt):
```json
{
    "id": "d4e5f6a7-b8c9-0123-def1-234567890123",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "name": "AgentDebt",
    "description": "Handles customer debt lookups by MST or salesperson",
    "llm_provider": "openai",
    "llm_model": "gpt-4o-mini",
    "system_prompt": "You are a financial assistant that helps users check outstanding debts. Use the available tools to look up debt information by MST (tax code) or salesperson name. Always provide clear, concise answers with specific debt amounts.",
    "temperature": 0.7,
    "max_tokens": 2000,
    "memory_config": {
        "type": "buffer",
        "max_messages": 10
    },
    "tool_ids": [
        "a7b8c9d0-e1f2-3456-a789-012345678901",  // get_debt_by_mst
        "b8c9d0e1-f2a3-4567-b890-123456789012"   // get_debt_by_salesman
    ],
    "is_active": true,
    "created_at": "2025-01-15T12:00:00Z",
    "updated_at": "2025-01-15T12:00:00Z"
}
```

---

### 6. tenant_llm_configs

**Purpose**: Per-tenant LLM provider credentials (encrypted API keys, custom endpoints, model preferences).

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Config unique identifier |
| `tenant_id` | UUID | FK(tenants.id) ON DELETE CASCADE, NOT NULL | Owning tenant |
| `provider` | VARCHAR(50) | CHECK IN ('openai', 'gemini', 'openrouter'), NOT NULL | LLM provider name |
| `api_key` | VARCHAR(255) | NOT NULL | Encrypted API key (use application-level encryption) |
| `base_url` | VARCHAR(255) | NULLABLE | Custom API endpoint (for OpenRouter or self-hosted models) |
| `default_model` | VARCHAR(100) | NOT NULL | Default model for this provider |
| `is_active` | BOOLEAN | DEFAULT TRUE | Enable/disable provider |
| `priority` | INTEGER | DEFAULT 1 | Failover priority (1 = primary, 2 = backup, etc.) |
| `created_at` | TIMESTAMP | DEFAULT now() | Record creation timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last modification timestamp |

**Indexes**:
- `idx_tenant_llm_configs_tenant_id` ON `tenant_id` (tenant's LLM configs)
- `idx_tenant_llm_configs_provider` ON `provider` (provider usage analytics)

**Validation Rules**:
- `api_key` must be encrypted before storage (use `cryptography.fernet` or similar)
- `priority` determines failover order (lower number = higher priority)

**Example Data**:
```json
{
    "id": "a8b9c0d1-e2f3-4567-a890-123456789012",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "provider": "openai",
    "api_key": "gAAAAABf...[encrypted]",  // Encrypted "sk-proj-abc123..."
    "base_url": null,
    "default_model": "gpt-4o-mini",
    "is_active": true,
    "priority": 1,
    "created_at": "2025-01-15T10:30:00Z",
    "updated_at": "2025-01-15T10:30:00Z"
}
```

---

### 7. tool_configs

**Purpose**: Global tool registry (shared across tenants); defines tool implementations, input schemas, and configurations.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Tool unique identifier |
| `tool_name` | VARCHAR(100) | UNIQUE, NOT NULL | Tool identifier (e.g., 'get_debt_by_mst') |
| `tool_class` | VARCHAR(100) | NOT NULL | Implementation class (HTTPGetTool, RAGTool, DBQueryTool) |
| `display_name` | VARCHAR(255) | NOT NULL | Human-readable name |
| `description` | TEXT | NOT NULL | Tool purpose and usage instructions |
| `input_schema` | JSONB | NOT NULL | JSON Schema for tool inputs (validated by Pydantic) |
| `config` | JSONB | DEFAULT '{}' | Tool-specific configuration (API endpoints, credentials) |
| `is_active` | BOOLEAN | DEFAULT TRUE | Global enable/disable |
| `created_at` | TIMESTAMP | DEFAULT now() | Record creation timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last modification timestamp |

**Indexes**:
- `idx_tool_configs_tool_name` ON `tool_name` (unique name lookup)
- `idx_tool_configs_is_active` ON `is_active` (filter active tools)

**Validation Rules**:
- `input_schema` must be valid JSON Schema (validated at API layer)
- `config` schema varies by `tool_class` (HTTPGetTool requires `base_url`, `endpoint`, etc.)

**Example Data** (get_debt_by_mst):
```json
{
    "id": "a7b8c9d0-e1f2-3456-a789-012345678901",
    "tool_name": "get_debt_by_mst",
    "tool_class": "HTTPGetTool",
    "display_name": "Get Debt by MST",
    "description": "Retrieves customer debt information using MST (tax identification number)",
    "input_schema": {
        "type": "object",
        "properties": {
            "mst": {
                "type": "string",
                "description": "Customer tax ID (MST)",
                "pattern": "^[0-9]{10}$"
            }
        },
        "required": ["mst"]
    },
    "config": {
        "base_url": "https://api.example.com/debt",
        "endpoint": "/by-mst/{mst}",
        "method": "GET",
        "headers": {
            "Authorization": "Bearer {api_key}"
        },
        "timeout": 10
    },
    "is_active": true,
    "created_at": "2025-01-15T11:00:00Z",
    "updated_at": "2025-01-15T11:00:00Z"
}
```

---

### 8. tenant_tool_permissions

**Purpose**: Junction table controlling which tools each tenant can enable for their agents (includes rate limits).

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Permission unique identifier |
| `tenant_id` | UUID | FK(tenants.id) ON DELETE CASCADE, NOT NULL | Tenant |
| `tool_id` | UUID | FK(tool_configs.id) ON DELETE CASCADE, NOT NULL | Tool |
| `is_enabled` | BOOLEAN | DEFAULT TRUE | Tenant-specific enable/disable |
| `rate_limit` | INTEGER | DEFAULT 60 | Max tool calls per minute (per tenant) |
| `created_at` | TIMESTAMP | DEFAULT now() | Permission granted timestamp |

**Indexes**:
- `idx_tenant_tool_perms_tenant_id` ON `tenant_id` (tenant's allowed tools)
- `idx_tenant_tool_perms_tool_id` ON `tool_id` (tool usage analytics)
- `unique_tenant_tool` UNIQUE constraint on `(tenant_id, tool_id)` (prevent duplicates)

**Validation Rules**:
- `rate_limit` must be > 0 (enforced at application layer during tool execution)

**Example Data**:
```json
{
    "id": "b9c0d1e2-f3a4-5678-b901-234567890123",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "tool_id": "a7b8c9d0-e1f2-3456-a789-012345678901",  // get_debt_by_mst
    "is_enabled": true,
    "rate_limit": 100,
    "created_at": "2025-01-15T11:30:00Z"
}
```

---

### 9. knowledge_documents

**Purpose**: Uploaded documents for RAG (knowledge base); tracks files, content, indexing status, and ChromaDB references.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | Document unique identifier |
| `tenant_id` | UUID | FK(tenants.id) ON DELETE CASCADE, NOT NULL | Owning tenant |
| `title` | VARCHAR(255) | NOT NULL | Document title/filename |
| `content` | TEXT | NULLABLE | Extracted text content (from PDF/DOCX) |
| `file_path` | VARCHAR(512) | NOT NULL | Storage path (S3, local filesystem) |
| `file_type` | VARCHAR(50) | CHECK IN ('pdf', 'docx', 'txt', 'image'), NOT NULL | File format |
| `metadata` | JSONB | DEFAULT '{}' | Custom attributes (author, tags, source) |
| `chroma_collection_id` | VARCHAR(255) | NULLABLE | ChromaDB collection reference (tenant_{tenant_id}_knowledge) |
| `is_indexed` | BOOLEAN | DEFAULT FALSE | Indexing status (TRUE after embedding complete) |
| `created_at` | TIMESTAMP | DEFAULT now() | Upload timestamp |
| `updated_at` | TIMESTAMP | DEFAULT now() | Last modification timestamp |

**Indexes**:
- `idx_knowledge_docs_tenant_id` ON `tenant_id` (tenant's documents)
- `idx_knowledge_docs_is_indexed` ON `is_indexed` (filter indexed documents)
- `idx_knowledge_docs_file_type` ON `file_type` (analytics by type)

**Validation Rules**:
- `is_indexed` transitions: `FALSE` (uploaded) → `TRUE` (embedding complete) → no reversions
- `chroma_collection_id` format: `tenant_{tenant_id}_knowledge` (enforced at application layer)

**Example Data**:
```json
{
    "id": "c0d1e2f3-a4b5-6789-c012-345678901234",
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "title": "Debt Collection Policy 2025.pdf",
    "content": "This policy outlines procedures for debt collection...",
    "file_path": "/uploads/tenant_a1b2/doc_c0d1.pdf",
    "file_type": "pdf",
    "metadata": {
        "author": "Finance Department",
        "tags": ["policy", "debt", "collections"],
        "upload_source": "admin_dashboard"
    },
    "chroma_collection_id": "tenant_a1b2c3d4_knowledge",
    "is_indexed": true,
    "created_at": "2025-01-16T09:00:00Z",
    "updated_at": "2025-01-16T09:05:00Z"
}
```

---

### 10. file_uploads

**Purpose**: Files attached to conversations (images, PDFs sent by users in chat); tracks processing status and extracted text.

**Columns**:

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | File unique identifier |
| `conversation_id` | UUID | FK(conversations.id) ON DELETE CASCADE, NOT NULL | Parent conversation |
| `file_name` | VARCHAR(255) | NOT NULL | Original filename |
| `file_path` | VARCHAR(512) | NOT NULL | Storage path (S3, local filesystem) |
| `file_type` | VARCHAR(50) | NOT NULL | MIME type (image/png, application/pdf) |
| `file_size` | INTEGER | CHECK > 0, NOT NULL | File size in bytes |
| `processed` | BOOLEAN | DEFAULT FALSE | Processing status (OCR, text extraction) |
| `extracted_text` | TEXT | NULLABLE | Extracted text content (for images, PDFs) |
| `metadata` | JSONB | DEFAULT '{}' | Additional attributes (dimensions, pages, OCR confidence) |
| `created_at` | TIMESTAMP | DEFAULT now() | Upload timestamp |

**Indexes**:
- `idx_file_uploads_conversation_id` ON `conversation_id` (conversation attachments)
- `idx_file_uploads_processed` ON `processed` (filter processed files)

**Validation Rules**:
- `file_size` must be <= 50MB (enforced at API layer before upload)
- `processed` transitions: `FALSE` (uploaded) → `TRUE` (extraction complete)

**Example Data**:
```json
{
    "id": "d1e2f3a4-b5c6-7890-d123-456789012345",
    "conversation_id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
    "file_name": "invoice_2025_01.pdf",
    "file_path": "/uploads/conversation_c3d4/invoice.pdf",
    "file_type": "application/pdf",
    "file_size": 245678,
    "processed": true,
    "extracted_text": "Invoice #2025-001\nAmount Due: $15,432.50...",
    "metadata": {
        "pages": 3,
        "ocr_confidence": 0.95
    },
    "created_at": "2025-01-16T14:35:00Z"
}
```

---

## Relationships Summary

### One-to-Many Relationships

1. **tenants → users**: One tenant has many users
   - FK: `users.tenant_id → tenants.id`
   - Cascade: ON DELETE CASCADE (remove all users if tenant deleted)

2. **tenants → agent_configs**: One tenant has many agents
   - FK: `agent_configs.tenant_id → tenants.id`
   - Cascade: ON DELETE CASCADE

3. **tenants → tenant_llm_configs**: One tenant has many LLM provider configs
   - FK: `tenant_llm_configs.tenant_id → tenants.id`
   - Cascade: ON DELETE CASCADE

4. **tenants → knowledge_documents**: One tenant has many documents
   - FK: `knowledge_documents.tenant_id → tenants.id`
   - Cascade: ON DELETE CASCADE

5. **users → conversations**: One user has many conversations
   - FK: `conversations.user_id → users.id`
   - Cascade: ON DELETE CASCADE

6. **agent_configs → conversations**: One agent handles many conversations
   - FK: `conversations.agent_id → agent_configs.id`
   - Cascade: ON DELETE SET NULL (preserve conversations if agent deleted)

7. **conversations → messages**: One conversation has many messages
   - FK: `messages.conversation_id → conversations.id`
   - Cascade: ON DELETE CASCADE

8. **conversations → file_uploads**: One conversation has many attachments
   - FK: `file_uploads.conversation_id → conversations.id`
   - Cascade: ON DELETE CASCADE

### Many-to-Many Relationships

9. **tenants ↔ tool_configs**: Many-to-many via `tenant_tool_permissions`
   - Junction table enforces which tools each tenant can enable
   - Includes permission-specific attributes: `is_enabled`, `rate_limit`

---

## Index Strategy

### Multi-Tenant Queries
All tenant-scoped tables have B-tree indexes on `tenant_id` to optimize filtering:
- `idx_users_tenant_id`
- `idx_agent_configs_tenant_id`
- `idx_knowledge_docs_tenant_id`
- `idx_tenant_llm_configs_tenant_id`

### Lookup Optimization
Unique constraint indexes for fast authentication and lookups:
- `idx_tenants_api_key` (unique, widget authentication)
- `idx_tool_configs_tool_name` (unique, tool resolution)

### Time-Series Queries
Chronological indexes for conversation history and analytics:
- `idx_messages_created_at` (message ordering)
- `idx_conversations_updated_at` (recent conversations)

### Status Filtering
B-tree indexes on boolean flags for common filters:
- `idx_tenants_is_active`
- `idx_agent_configs_is_active`
- `idx_knowledge_docs_is_indexed`

---

## Migration Script (Alembic)

### File: `alembic/versions/001_init_base_schema.py`

Generated via: `alembic revision --autogenerate -m "init_base_schema"`

**Key Points**:
- Use `gen_random_uuid()` for UUID defaults (PostgreSQL 13+ built-in)
- `TIMESTAMP DEFAULT now()` for created_at (immutable)
- `TIMESTAMP DEFAULT now() ON UPDATE now()` for updated_at (use trigger in PostgreSQL)
- Foreign key constraints with `ON DELETE CASCADE` or `SET NULL` as appropriate
- GIN indexes on JSONB columns for fast queries: `CREATE INDEX idx_agent_configs_memory_config ON agent_configs USING GIN (memory_config);`

---

## Seed Data Requirements

### Demo Tenant
- Name: "Demo Company"
- API key: `demo_key_12345` (development only)
- Settings: `{"max_agents": 5, "max_conversations_per_day": 1000}`

### AgentDebt Agent
- Linked to Demo Tenant
- LLM: OpenAI GPT-4o-mini
- System prompt: Financial assistant for debt lookups
- Tools: `get_debt_by_mst`, `get_debt_by_salesman`

### Initial Tools
1. **get_debt_by_mst** (HTTPGetTool)
2. **get_debt_by_salesman** (HTTPGetTool)
3. **search_knowledge** (RAGTool)

All seeded via `scripts/seed_db.py` (run after initial migration).

---

## Validation and Constraints

### Application-Level Validation (Pydantic)
- Agent temperature: 0.0 ≤ value ≤ 2.0
- Tool rate limits: > 0
- JSON schema validation for `input_schema`, `memory_config`, `tool_ids`

### Database-Level Constraints
- CHECK constraints on enums (`role`, `llm_provider`, `file_type`)
- UNIQUE constraints on `(tenant_id, tool_id)` in `tenant_tool_permissions`
- NOT NULL constraints on all foreign keys except `conversations.agent_id`

### Triggers (PostgreSQL)
```sql
-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
   NEW.updated_at = now();
   RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_tenants_updated_at BEFORE UPDATE ON tenants
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- (Repeat for all tables with updated_at column)
```

---

## Next Steps

1. **Generate SQLAlchemy Models**: Create `app/models/*.py` from this schema
2. **Create Alembic Migration**: `alembic revision --autogenerate -m "init_base_schema"`
3. **Run Migration**: `alembic upgrade head`
4. **Execute Seed Script**: `python scripts/seed_db.py`
5. **Verify Schema**: `psql -d agenthub -c "\d+ tenants"` (check all tables created)

Schema ready for Phase 2 (API Contract Generation).
