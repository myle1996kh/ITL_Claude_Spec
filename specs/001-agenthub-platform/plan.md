# Implementation Plan: AgentHub Multi-Tenant AI Agent Platform

**Branch**: `001-agenthub-platform` | **Date**: 2025-10-20 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-agenthub-platform/spec.md`

## Summary

AgentHub is a production-ready, multi-tenant AI agent platform that enables businesses to deploy configurable AI agents via an embeddable web widget. The platform follows a configuration-over-code philosophy where agents, tools, and LLM providers are managed through database-stored configurations accessible via an admin dashboard—eliminating the need for code deployments when customizing agent behavior.

**Primary Requirement**: Multi-tenant SaaS platform with database-driven agent orchestration, modular tool system, RAG knowledge base, and real-time conversational interface.

**Technical Approach**:
- **Backend**: Python 3.11+ with FastAPI (async) + LangChain/LangGraph for agent orchestration
- **Data Layer**: PostgreSQL 15+ (primary) + Redis 7.x (cache) + ChromaDB (vector store)
- **Frontend**: React 18 + Vite admin dashboard; Vanilla JS embeddable widget
- **Architecture**: Async-first with tenant isolation enforced at query level; tools loaded dynamically from database

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, LangChain 0.3+, LangGraph, SQLAlchemy 2.0 (async), Alembic, Pydantic v2
**Storage**: PostgreSQL 15+ (primary data), Redis 7.x (cache/sessions), ChromaDB (vector embeddings)
**Testing**: Pytest (backend unit/integration), Jest (frontend), contract testing for APIs
**Target Platform**: Linux server (Docker containers), web browsers (Chrome, Firefox, Safari, Edge)
**Project Type**: Web application (backend API + frontend dashboard + embeddable widget)
**Performance Goals**:
- 1,000 concurrent conversations without degradation
- <3s response time (95th percentile, excluding LLM processing)
- Agent cache hit rate >80% (Redis TTL: 1 hour)
- Knowledge base search <2s (90% of queries)

**Constraints**:
- Multi-tenant data isolation enforced at database query level (tenant_id filtering mandatory)
- Async I/O required for all database, cache, and external API operations
- Configuration changes must apply immediately without code deployment
- LLM provider credentials stored per-tenant (encrypted at rest)

**Scale/Scope**:
- Initial target: 100 tenants, 10k conversations/day
- Database: 10 core tables with UUID PKs, JSONB configuration fields
- API: RESTful endpoints + WebSocket for real-time messaging
- Admin dashboard: ~15-20 screens (tenant mgmt, agent config, analytics, knowledge base)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: Configuration Over Code ✅

**Status**: PASS

- ✅ Agent behaviors stored in `agent_configs` table with `system_prompt`, `memory_config` JSONB
- ✅ Tools registered in `tool_configs` table with `input_schema`, `config` JSONB
- ✅ LLM credentials in `tenant_llm_configs` table (per-tenant provider selection)
- ✅ Runtime modifications via admin dashboard without deployment
- ✅ Dynamic ToolLoader reads from database, not hardcoded imports

**Verification**: Admin can create/modify agents and tools purely through UI; changes reflected immediately in conversations.

### Principle II: Multi-Tenant Isolation (NON-NEGOTIABLE) ✅

**Status**: PASS

- ✅ All tenant-scoped tables include `tenant_id UUID FK` (enforced in schema)
- ✅ SQLAlchemy query filters include `.filter(Model.tenant_id == current_tenant_id)` for all data access
- ✅ Junction tables for shared resources: `tenant_tool_permissions`, `tenant_llm_configs`
- ✅ API authentication extracts tenant_id from API key before any data queries
- ✅ Redis cache keys namespaced by tenant_id: `tenant:{tenant_id}:agent:{agent_id}`

**Verification**: Security tests confirm zero cross-tenant data leakage; each tenant sees only their data.

### Principle III: Async-First Architecture ✅

**Status**: PASS

- ✅ Database: SQLAlchemy async engine with `AsyncSession`, all queries use `await`
- ✅ FastAPI endpoints: All I/O-bound routes declared `async def`
- ✅ External APIs: LLM calls via `httpx` AsyncClient, LangChain async providers
- ✅ Background tasks: Document indexing, file processing offloaded to async workers
- ✅ Cache: `redis.asyncio` client for non-blocking Redis operations

**Verification**: Load testing confirms 1,000 concurrent requests without thread blocking; no synchronous I/O in request paths.

### Principle IV: Modular Tool System ✅

**Status**: PASS

- ✅ All tools inherit from LangChain `BaseTool` or `StructuredTool`
- ✅ Tool registration via `tool_configs` table entries, not code imports
- ✅ Input schemas stored as JSON Schema in `tool_configs.input_schema` JSONB
- ✅ Tenant permissions in `tenant_tool_permissions` with `is_enabled`, `rate_limit`
- ✅ Tool execution errors logged and returned gracefully without runtime crashes

**Verification**: New tool added to database without code changes; agent can use it immediately after tenant enables permission.

### Principle V: LangChain Orchestration ✅

**Status**: PASS

- ✅ Agent workflows built with LangGraph state machines (not custom FSMs)
- ✅ Message history via `PostgresChatMessageHistory` (LangChain memory integration)
- ✅ Redis caching layer for recent messages (performance optimization)
- ✅ LLM routing through LangChain providers: `ChatOpenAI`, `ChatGoogleGenerativeAI`, OpenRouter
- ✅ Tool execution via LangChain `Tool` interfaces (standard `_run`, `_arun` methods)

**Verification**: Agent orchestration uses LangChain abstractions; custom logic extends base classes only.

### Overall Gate Status: ✅ PASS - Proceed to Phase 0

No constitution violations detected. Architecture fully aligned with all 5 core principles.

## Project Structure

### Documentation (this feature)

```
specs/001-agenthub-platform/
├── plan.md              # This file (/speckit.plan output)
├── research.md          # Phase 0 research findings
├── data-model.md        # Phase 1 database schema & entities
├── quickstart.md        # Phase 1 setup guide
├── contracts/           # Phase 1 API contracts
│   ├── openapi.yaml     # REST API specification
│   └── websocket.md     # WebSocket protocol
├── checklists/
│   └── requirements.md  # Spec quality validation
└── spec.md              # Feature specification
```

### Source Code (repository root)

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Settings (Pydantic BaseSettings)
│   │   ├── database.py            # Async engine, Base, SessionLocal
│   │   ├── security.py            # API key validation, tenant extraction
│   │   └── cache.py               # Redis client initialization
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                # Base model with UUID PK, timestamps
│   │   ├── tenant.py              # Tenants model
│   │   ├── user.py                # Users model
│   │   ├── conversation.py        # Conversations, Messages models
│   │   ├── agent.py               # AgentConfigs model
│   │   ├── llm.py                 # TenantLLMConfigs model
│   │   ├── tool.py                # ToolConfigs, TenantToolPermissions models
│   │   └── knowledge.py           # KnowledgeDocuments, FileUploads models
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── tenant.py              # Pydantic schemas for tenants
│   │   ├── agent.py               # Pydantic schemas for agents
│   │   └── conversation.py        # Pydantic schemas for conversations
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                # Dependency injection (DB session, tenant)
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py          # API v1 router aggregation
│   │   │   ├── tenants.py         # Tenant CRUD endpoints
│   │   │   ├── agents.py          # Agent CRUD endpoints
│   │   │   ├── conversations.py   # Conversation endpoints
│   │   │   ├── tools.py           # Tool management endpoints
│   │   │   ├── knowledge.py       # Knowledge base upload endpoints
│   │   │   └── chat.py            # Chat WebSocket endpoint
│   ├── services/
│   │   ├── __init__.py
│   │   ├── agent_loader.py        # AgentLoader (cache + DB)
│   │   ├── tool_loader.py         # ToolLoader (dynamic from DB)
│   │   ├── llm_provider.py        # LLM provider factory
│   │   ├── memory_service.py      # PostgresChatMessageHistory wrapper
│   │   ├── knowledge_service.py   # ChromaDB indexing/search
│   │   └── orchestrator.py        # LangGraph agent orchestration
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base.py                # Base tool interface
│   │   ├── http_get_tool.py       # HTTPGetTool implementation
│   │   ├── rag_tool.py            # RAGTool (knowledge search)
│   │   └── db_query_tool.py       # DatabaseQueryTool (future)
│   └── utils/
│       ├── __init__.py
│       ├── embeddings.py          # Embedding generation
│       └── chunking.py            # Document chunking
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_init_base_schema.py  # Initial 10-table migration
├── scripts/
│   ├── seed_db.py                 # Demo tenant + AgentDebt + tools
│   └── migrate.py                 # Alembic migration helper
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures (DB, client)
│   ├── unit/
│   │   ├── test_agent_loader.py
│   │   └── test_tool_loader.py
│   ├── integration/
│   │   ├── test_agent_orchestration.py
│   │   └── test_tenant_isolation.py
│   └── contract/
│       ├── test_api_contracts.py
│       └── test_websocket_protocol.py
├── requirements.txt               # Production dependencies
├── requirements-dev.txt           # Development dependencies
├── Dockerfile
├── docker-compose.yml             # PostgreSQL + Redis + backend
├── .env.example
└── README.md

frontend/
├── admin/                         # React admin dashboard
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── AgentForm.tsx
│   │   │   ├── ToolManager.tsx
│   │   │   └── Analytics.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Agents.tsx
│   │   │   ├── Knowledge.tsx
│   │   │   └── Settings.tsx
│   │   ├── services/
│   │   │   └── api.ts             # API client
│   │   └── stores/
│   │       └── useStore.ts        # Zustand store
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── widget/                        # Embeddable chat widget
│   ├── src/
│   │   ├── index.ts               # Widget entry point
│   │   ├── widget.ts              # Widget class
│   │   ├── ui.ts                  # UI rendering
│   │   └── websocket.ts           # WebSocket client
│   ├── dist/                      # Built widget bundle
│   ├── package.json
│   └── webpack.config.js
└── README.md
```

**Structure Decision**:

Selected **Option 2: Web application** structure due to distinct backend API + frontend dashboard + embeddable widget requirements. Backend and frontend are separate projects sharing API contracts.

- **Backend**: Python/FastAPI async API server with LangChain orchestration
- **Frontend Admin**: React SPA for tenant management and agent configuration
- **Frontend Widget**: Standalone vanilla JS bundle embeddable on client sites

This separation enables:
- Independent deployment cycles (backend vs frontend)
- Different tech stacks optimized for each purpose (Python async backend, React admin UI, lightweight vanilla JS widget)
- Clear API contract boundaries enforced by OpenAPI spec

## Complexity Tracking

*No constitution violations detected. This section remains empty.*

