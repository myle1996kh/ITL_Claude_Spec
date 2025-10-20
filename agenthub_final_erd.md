# 🧩 AgentHub Final ERD (v1.0)

This ERD defines the finalized database schema for the **AgentHub multi-tenant AI chatbot platform**, aligned with the latest specifications and constitution. It is fully Mermaid-compatible and validated for SpecKit + Qwen workflows.

```mermaid
erDiagram

    TENANTS {
        string id PK
        string name
        string domain
        string api_key
        boolean is_active
        string settings
        datetime created_at
        datetime updated_at
    }

    USERS {
        string id PK
        string tenant_id FK
        string session_id
        string email
        string metadata
        datetime created_at
        datetime last_seen
    }

    CONVERSATIONS {
        string id PK
        string user_id FK
        string agent_id FK
        string title
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    MESSAGES {
        string id PK
        string conversation_id FK
        string role
        string content
        string tool_calls
        string tool_call_id
        string metadata
        datetime created_at
    }

    AGENT_CONFIGS {
        string id PK
        string tenant_id FK
        string name
        string description
        string llm_provider
        string llm_model
        string system_prompt
        float temperature
        int max_tokens
        string memory_config
        string tool_ids
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    TENANT_LLM_CONFIGS {
        string id PK
        string tenant_id FK
        string provider
        string api_key
        string base_url
        string default_model
        boolean is_active
        int priority
        datetime created_at
        datetime updated_at
    }

    TOOL_CONFIGS {
        string id PK
        string tool_name
        string tool_class
        string display_name
        string description
        string input_schema
        string config
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    TENANT_TOOL_PERMISSIONS {
        string id PK
        string tenant_id FK
        string tool_id FK
        boolean is_enabled
        int rate_limit
        datetime created_at
    }

    KNOWLEDGE_DOCUMENTS {
        string id PK
        string tenant_id FK
        string title
        string content
        string file_path
        string file_type
        string metadata
        string chroma_collection_id
        boolean is_indexed
        datetime created_at
        datetime updated_at
    }

    FILE_UPLOADS {
        string id PK
        string conversation_id FK
        string file_name
        string file_path
        string file_type
        int file_size
        boolean processed
        string extracted_text
        string metadata
        datetime created_at
    }

    %% ========== RELATIONSHIPS ==========

    TENANTS ||--o{ USERS : has
    TENANTS ||--o{ AGENT_CONFIGS : has
    TENANTS ||--o{ TENANT_LLM_CONFIGS : configures
    TENANTS ||--o{ TENANT_TOOL_PERMISSIONS : grants
    TENANTS ||--o{ KNOWLEDGE_DOCUMENTS : owns

    USERS ||--o{ CONVERSATIONS : starts
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ FILE_UPLOADS : attaches
    AGENT_CONFIGS ||--o{ CONVERSATIONS : responds_to

    TOOL_CONFIGS ||--o{ TENANT_TOOL_PERMISSIONS : allowed_for
```

---

### ✅ Validation Summary
- Multi-tenant isolation enforced (`tenant_id` in all relevant tables)
- Modular Tool + Agent architecture ready for MCP integration
- Async-compatible schema (SQLAlchemy 2.0)
- Standardized timestamps and UUIDs
- Ready for Alembic migration generation

---

### 🔗 Next Step
Run this command in Qwen or SpecKit to initialize your backend schema:
```bash
/speckit.plan "Implement PostgreSQL schema for AgentHub based on docs/erd.mmd.
Use async SQLAlchemy 2.0 models, Alembic migrations, UUID PKs, and created_at/updated_at fields.
Ensure tenant isolation and caching references.
Seed initial tenant, agent, and tools."
```

