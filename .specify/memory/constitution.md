<!--
SYNC IMPACT REPORT
==================
Version Change: 0.0.0 → 1.0.0
Created: 2025-10-20
Rationale: Initial constitution creation for AgentHub project

Principles Defined:
- Configuration Over Code
- Multi-Tenant Isolation
- Async-First Architecture
- Modular Tool System
- LangChain Orchestration

Added Sections:
- Core Principles (5 principles)
- Technology Stack Requirements
- Development Workflow & Quality Gates
- Governance

Templates Status:
✅ plan-template.md - reviewed, constitution check section compatible
✅ spec-template.md - reviewed, requirements structure compatible
✅ tasks-template.md - reviewed, phase structure supports principles

Follow-up TODOs:
- None (all placeholders filled)

Notes:
- This is the initial constitution for AgentHub
- All principles derived from provided tech stack and design philosophy
- Version 1.0.0 reflects first official ratification
-->

# AgentHub Constitution

## Core Principles

### I. Configuration Over Code

Every feature MUST prioritize database-driven configuration over hardcoded logic.

**Rules**:
- Agent behaviors, tools, and LLM configurations MUST be stored in database tables (e.g., `AGENT_CONFIGS`, `TOOL_CONFIGS`, `TENANT_LLM_CONFIGS`)
- Runtime modifications MUST NOT require code deployments
- New tools MUST be added via the dynamic `ToolLoader` system, not direct code imports
- System behavior changes MUST be achievable through admin UI updates

**Rationale**: Configuration-driven architecture enables non-technical users to customize agents, supports rapid iteration without deployments, and maintains consistency across multi-tenant environments.

### II. Multi-Tenant Isolation (NON-NEGOTIABLE)

All data access MUST enforce tenant boundaries at the database query level.

**Rules**:
- Every SQLAlchemy query MUST include `tenant_id` filter where applicable
- Shared resources (tools, LLM configs) MUST use junction tables (`TENANT_TOOL_PERMISSIONS`, `TENANT_LLM_CONFIGS`) for tenant-specific permissions
- API endpoints MUST validate tenant context from authentication tokens before data access
- Cross-tenant data leakage MUST be treated as a critical security vulnerability
- Database migrations MUST preserve tenant isolation constraints

**Rationale**: Multi-tenancy is the architectural foundation of AgentHub. Tenant isolation failures compromise security, compliance, and trust. This principle is non-negotiable and supersedes performance or convenience considerations.

### III. Async-First Architecture

All I/O-bound operations MUST use asynchronous patterns.

**Rules**:
- Database operations MUST use SQLAlchemy async sessions (`AsyncSession`)
- External API calls (LLM providers, tools) MUST use `async`/`await` or `asyncio` primitives
- Background tasks (document indexing, file processing) MUST use async task queues
- FastAPI endpoints MUST be declared with `async def` where any I/O occurs
- Blocking operations (file uploads, ChromaDB writes) MUST be offloaded to background workers

**Rationale**: Async operations prevent thread blocking, enable high concurrency for multi-tenant workloads, and align with FastAPI's native async capabilities. Synchronous I/O creates scalability bottlenecks.

### IV. Modular Tool System

Tools MUST be independently testable, discoverable, and pluggable.

**Rules**:
- Each tool MUST be a standalone class implementing a standard interface (e.g., `BaseTool` from LangChain)
- Tool registration MUST occur via database entries in `TOOL_CONFIGS`, not code-level imports
- Tool input schemas MUST be defined using JSON Schema or Pydantic models stored in `TOOL_CONFIGS.input_schema`
- Tools MUST be tenant-permissioned via `TENANT_TOOL_PERMISSIONS` table
- Tool execution failures MUST NOT crash the agent runtime; errors MUST be logged and returned gracefully

**Rationale**: Modular tools enable dynamic extension (e.g., `HTTPGetTool`, `RAGTool`, `DBQueryTool`), support MCP integration, and allow tenants to selectively enable capabilities without global system changes.

### V. LangChain Orchestration

Agent logic and conversation flows MUST use LangChain abstractions.

**Rules**:
- Agent state machines MUST be built with LangGraph (not custom FSMs)
- Message history MUST use `PostgresChatMessageHistory` with Redis caching layer
- LLM invocations MUST route through LangChain providers (OpenAI, Gemini, OpenRouter)
- Tool execution MUST integrate via LangChain's `Tool` or `StructuredTool` interfaces
- Custom orchestration logic MUST extend LangChain base classes, not replace them

**Rationale**: LangChain provides battle-tested abstractions for memory, tools, and agent workflows. Reinventing these patterns introduces bugs and maintenance burden. Standardizing on LangChain ensures ecosystem compatibility and leverages community improvements.

## Technology Stack Requirements

### Backend Stack (Mandatory)
- **Python**: 3.11+ (required for modern async features)
- **Framework**: FastAPI (async endpoints required)
- **ORM**: SQLAlchemy 2.0+ (async mode only)
- **Database**: PostgreSQL 15+ (primary data store)
- **Migrations**: Alembic (versioned schema changes)
- **Cache**: Redis 7.x (session cache, rate limiting)
- **Vector Store**: ChromaDB (knowledge base embeddings)
- **AI Framework**: LangChain 0.3+ + LangGraph (agent orchestration)
- **LLM Providers**: OpenAI GPT-4, Gemini 1.5, OpenRouter (multi-provider support)

### Frontend Stack (Mandatory)
- **Admin UI**: React 18 + Vite + Zustand (state management)
- **Widget**: Vanilla JS or React component (embeddable chat widget)
- **Styling**: TailwindCSS (consistent design system)
- **Testing**: Jest (frontend unit tests), Pytest (backend tests)

### DevOps Requirements
- **Containerization**: Docker + Docker Compose (local development and deployment)
- **CI/CD**: GitHub Actions (automated testing and deployment)
- **Monitoring**: Prometheus + Grafana (metrics and alerting)
- **Logging**: Structured JSON logs (consistent with observability stack)
- **Future**: Kubernetes readiness (horizontal scaling support)

### Technology Constraints
- **Database driver**: `asyncpg` for PostgreSQL async connections
- **Redis client**: `redis-py` with async support
- **HTTP clients**: `httpx` (async HTTP for tool implementations)
- **JSON validation**: Pydantic v2 (data models and API validation)

## Development Workflow & Quality Gates

### Code Review Requirements
- **Multi-Tenancy**: Every PR touching data access MUST include tenant isolation verification
- **Async Compliance**: Reviewers MUST flag synchronous I/O in request paths
- **Configuration Check**: New features MUST default to database configuration, not environment variables or hardcoded values
- **Tool Modularity**: New tools MUST be added to `TOOL_CONFIGS` table with JSON schema validation
- **LangChain Alignment**: Custom agent logic MUST justify why LangChain abstractions are insufficient

### Testing Gates
- **Unit Tests**: Required for all business logic (SQLAlchemy models, service layers, tool classes)
- **Integration Tests**: Required for tenant isolation, tool execution, LLM provider switching
- **Contract Tests**: Required for API endpoints (FastAPI routes, admin UI interactions)
- **Performance Tests**: Required for async endpoints (target: <200ms p95 latency for chat responses excluding LLM calls)

### Pre-Deployment Checklist
- [ ] Database migrations tested with rollback scenarios
- [ ] Tenant isolation verified via automated tests
- [ ] Redis cache invalidation rules confirmed
- [ ] LLM provider failover tested (primary → fallback)
- [ ] Tool rate limits enforced per `TENANT_TOOL_PERMISSIONS`
- [ ] Structured logs include `tenant_id` and `conversation_id` for traceability

### Documentation Requirements
- **API Documentation**: OpenAPI/Swagger spec auto-generated from FastAPI routes
- **Tool Documentation**: Each tool MUST document input schema, output format, and failure modes in `TOOL_CONFIGS.description`
- **Admin Guides**: UI workflows for tenant setup, agent configuration, tool permissions
- **ERD Maintenance**: Database schema changes MUST update [agenthub_final_erd.md](agenthub_final_erd.md)

## Governance

### Amendment Procedure
1. **Proposal**: Submit proposed change via GitHub issue with justification
2. **Review**: Core maintainers review for consistency with project goals
3. **Approval**: Requires consensus from 2+ core maintainers
4. **Migration Plan**: Breaking changes MUST include migration guide for existing deployments
5. **Version Bump**: Update constitution version following semantic versioning (see below)

### Versioning Policy
- **MAJOR (X.0.0)**: Principle removal, redefinition, or technology stack changes (e.g., replacing SQLAlchemy)
- **MINOR (0.X.0)**: New principle additions, new mandatory technology requirements
- **PATCH (0.0.X)**: Clarifications, typo fixes, non-semantic wording improvements

### Compliance Review
- **Frequency**: Constitution compliance reviewed in every sprint retrospective
- **Violations**: Architectural debt from constitution violations MUST be tracked and prioritized
- **Justification**: Complexity introduced beyond these principles MUST be documented with explicit rationale (see "Complexity Tracking" in plan template)

### Conflict Resolution
- When this constitution conflicts with feature requirements, constitution principles take precedence
- Exceptions require documented justification and time-boxed re-evaluation
- Persistent conflicts indicate need for constitution amendment, not principle violations

**Version**: 1.0.0 | **Ratified**: 2025-10-20 | **Last Amended**: 2025-10-20
