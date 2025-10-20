# Tasks: AgentHub Multi-Tenant AI Agent Platform

**Input**: Design documents from `/specs/001-agenthub-platform/`
**Prerequisites**: plan.md (required), spec.md (required), data-model.md, contracts/, research.md, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions
- **Web app structure**: `backend/app/`, `frontend/admin/`, `frontend/widget/`
- Backend paths: `backend/app/core/`, `backend/app/models/`, `backend/app/services/`, `backend/app/api/v1/`
- Frontend paths: `frontend/admin/src/`, `frontend/widget/src/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create backend directory structure per plan.md (app/core, app/models, app/services, app/api, app/tools, app/utils)
- [x] T002 Create frontend directory structure (admin/, widget/)
- [ ] T003 [P] Initialize Python virtual environment and install dependencies (FastAPI, SQLAlchemy, LangChain, Alembic, Pydantic)
- [ ] T004 [P] Initialize Node.js projects for admin (React + Vite) and widget (vanilla JS)
- [ ] T005 [P] Configure linting tools (backend: black, isort, flake8; frontend: ESLint, Prettier)
- [x] T006 Create docker-compose.yml with PostgreSQL 15, Redis 7.x services
- [x] T007 Create backend/.env.example with DATABASE_URL, REDIS_URL, OPENAI_API_KEY placeholders
- [x] T008 Create backend/requirements.txt and backend/requirements-dev.txt

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T009 Implement database core in backend/app/core/database.py (AsyncEngine, Base, SessionLocal with asyncpg)
- [x] T010 [P] Implement Redis cache client in backend/app/core/cache.py (aioredis with tenant-namespaced keys)
- [x] T011 [P] Implement base model in backend/app/models/base.py (UUID PK, created_at, updated_at timestamps)
- [x] T012 Implement API key authentication in backend/app/core/security.py (extract tenant_id from X-API-Key header)
- [x] T013 Implement dependency injection in backend/app/api/deps.py (get_db AsyncSession, get_current_tenant)
- [x] T014 Initialize Alembic in backend/alembic/ (env.py configured for async, script.py.mako)
- [ ] T015 Create Alembic migration 001_init_base_schema.py for 10 tables (tenants, users, conversations, messages, agent_configs, tenant_llm_configs, tool_configs, tenant_tool_permissions, knowledge_documents, file_uploads)
- [x] T016 Create FastAPI app initialization in backend/app/main.py (CORS, routers, health endpoint)
- [x] T017 Implement application config in backend/app/core/config.py (Pydantic BaseSettings for env vars)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - End User Interacts with AI Agent via Widget (Priority: P1) 🎯 MVP

**Goal**: Enable website visitors to chat with AI agents via embeddable widget with real-time responses

**Independent Test**: Visitor embeds widget code, loads page, types message, receives AI response within 3 seconds; conversation persists across page refreshes

### Implementation for User Story 1

**Database Models** (depends on T011 base model):
- [x] T018 [P] [US1] Create Tenant model in backend/app/models/tenant.py (id, name, domain, api_key, is_active, settings JSONB)
- [x] T019 [P] [US1] Create User model in backend/app/models/user.py (id, tenant_id FK, session_id, email, metadata JSONB)
- [x] T020 [P] [US1] Create Conversation model in backend/app/models/conversation.py (id, user_id FK, agent_id FK, title, is_active)
- [x] T021 [P] [US1] Create Message model in backend/app/models/conversation.py (id, conversation_id FK, role, content, tool_calls JSONB)
- [x] T022 [P] [US1] Create AgentConfig model in backend/app/models/agent.py (id, tenant_id FK, llm_provider, system_prompt, memory_config JSONB, tool_ids JSONB)
- [x] T023 [P] [US1] Create TenantLLMConfig model in backend/app/models/llm.py (id, tenant_id FK, provider, api_key encrypted, base_url, default_model)
- [x] T024 [P] [US1] Create ToolConfig model in backend/app/models/tool.py (id, tool_name unique, tool_class, input_schema JSONB, config JSONB)
- [x] T025 [P] [US1] Create TenantToolPermission model in backend/app/models/tool.py (id, tenant_id FK, tool_id FK, is_enabled, rate_limit)

**Pydantic Schemas**:
- [x] T026 [P] [US1] Create conversation schemas in backend/app/schemas/conversation.py (ConversationCreate, ConversationResponse, MessageCreate, MessageResponse)
- [x] T027 [P] [US1] Create agent schemas in backend/app/schemas/agent.py (AgentConfigResponse)

**Core Services** (depends on T018-T025 models):
- [x] T028 [US1] Implement LLM provider factory in backend/app/services/llm_provider.py (ChatOpenAI, ChatGoogleGenerativeAI routing based on tenant config)
- [x] T029 [US1] Implement ToolLoader in backend/app/services/tool_loader.py (dynamic tool loading from tool_configs table with tenant permissions check)
- [x] T030 [US1] Implement AgentLoader in backend/app/services/agent_loader.py (load agent from DB, cache in Redis with 1h TTL, tenant_id namespacing)
- [x] T031 [US1] Implement MemoryService in backend/app/services/memory_service.py (PostgresChatMessageHistory wrapper with Redis caching for recent messages)
- [x] T032 [US1] Implement AgentOrchestrator in backend/app/services/orchestrator.py (LangGraph state machine, tool execution, message streaming)

**Tool Implementations**:
- [x] T033 [P] [US1] Create base tool interface in backend/app/tools/base.py (inherit from LangChain BaseTool)
- [x] T034 [P] [US1] Implement HTTPGetTool in backend/app/tools/http_get_tool.py (async HTTP requests with domain validation, rate limiting)
- [x] T035 [P] [US1] Implement RAGTool in backend/app/tools/rag_tool.py (ChromaDB search, placeholder for Phase 4)

**API Endpoints**:
- [x] T036 [US1] Implement chat WebSocket endpoint in backend/app/api/v1/chat.py (ws://host/ws/chat/{conversation_id}, authenticate via X-API-Key, stream tokens)
- [x] T037 [P] [US1] Implement conversation endpoints in backend/app/api/v1/conversations.py (GET /conversations, GET /conversations/{id}/messages)
- [x] T038 [P] [US1] Implement tenant endpoint in backend/app/api/v1/tenants.py (GET /tenants/me for current tenant info)
- [x] T039 [US1] Register API routes in backend/app/api/v1/router.py (aggregate all v1 endpoints)

**Frontend Widget**:
- [x] T040 [P] [US1] Create widget UI in frontend/widget/src/widget.ts (chat interface, message list, input box, collapsible)
- [x] T041 [P] [US1] Implement WebSocket client in frontend/widget/src/websocket.ts (connect to /ws/chat, send user messages, receive tokens/complete)
- [x] T042 [P] [US1] Implement localStorage session persistence in frontend/widget/src/storage.ts (save conversation_id, restore on page reload)
- [x] T043 [US1] Create widget initialization script in frontend/widget/src/index.ts (embed via <script> tag, extract data-api-key attribute)
- [ ] T044 [US1] Build widget bundle with Webpack/Rollup to frontend/widget/dist/embed.js (minified, single-file)
- [x] T045 [P] [US1] Create widget styles in frontend/widget/src/styles.css (responsive, mobile-friendly, Z-index management)
- [ ] T046 [US1] Create test HTML page in frontend/widget/test.html (2-line embed code example with demo API key)

**Seed Data**:
- [x] T047 [US1] Create seed script in backend/scripts/seed_db.py (Demo Tenant with api_key=demo_key_12345, AgentDebt agent, tools: get_debt_by_mst, get_debt_by_salesman, search_knowledge, tenant tool permissions)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently - widget embedded, user chats, agent responds using tools

---

## Phase 4: User Story 2 - Admin Configures Agent Behavior (Priority: P2)

**Goal**: Tenant owners can create/edit agents, configure tools, upload knowledge documents via admin dashboard without code deployment

**Independent Test**: Admin logs in, creates new agent with custom system prompt and tool selection, tests in widget preview, agent behaves as configured

### Implementation for User Story 2

**Pydantic Schemas**:
- [ ] T048 [P] [US2] Create agent config schemas in backend/app/schemas/agent.py (AgentConfigCreate, AgentConfigUpdate with validation)
- [ ] T049 [P] [US2] Create tool schemas in backend/app/schemas/tool.py (ToolConfigResponse, TenantToolPermissionUpdate)
- [ ] T050 [P] [US2] Create knowledge schemas in backend/app/schemas/knowledge.py (KnowledgeDocumentCreate, KnowledgeDocumentResponse)

**API Endpoints** (depends on US1 models):
- [ ] T051 [P] [US2] Implement agent CRUD endpoints in backend/app/api/v1/agents.py (GET /agents, POST /agents, GET /agents/{id}, PATCH /agents/{id}, DELETE /agents/{id} soft delete)
- [ ] T052 [P] [US2] Implement tool management endpoints in backend/app/api/v1/tools.py (GET /tools, GET /tools/permissions, PATCH /tools/permissions/{tool_id})
- [ ] T053 [US2] Invalidate agent cache in AgentLoader service when agent updated (Redis DEL tenant:{tenant_id}:agent:{agent_id})

**Frontend Admin Dashboard**:
- [ ] T054 [P] [US2] Create API client in frontend/admin/src/services/api.ts (axios/fetch wrapper with X-API-Key header, baseURL from env)
- [ ] T055 [P] [US2] Create Zustand store in frontend/admin/src/stores/useStore.ts (agents state, tools state, actions for CRUD)
- [ ] T056 [P] [US2] Create AgentForm component in frontend/admin/src/components/AgentForm.tsx (name, description, system_prompt textarea, temperature slider, tool checkboxes)
- [ ] T057 [P] [US2] Create ToolManager component in frontend/admin/src/components/ToolManager.tsx (list tools, toggle is_enabled, set rate_limit)
- [ ] T058 [US2] Create Agents page in frontend/admin/src/pages/Agents.tsx (list agents, create/edit modal, delete confirmation)
- [ ] T059 [US2] Create Settings page in frontend/admin/src/pages/Settings.tsx (tenant info, LLM provider configs)
- [ ] T060 [US2] Setup routing in frontend/admin/src/App.tsx (React Router: /dashboard, /agents, /tools, /knowledge, /settings)
- [ ] T061 [US2] Create main layout in frontend/admin/src/components/Layout.tsx (sidebar navigation, header with tenant name)

**Checkpoint**: Admin can fully manage agents and tools through dashboard; changes apply immediately to conversations

---

## Phase 5: User Story 3 - Tenant Owner Manages Multi-Tenant Isolation (Priority: P2)

**Goal**: Tenant registration, API key generation, LLM credential management, data isolation verification

**Independent Test**: Two tenants simultaneously configure agents with different LLM providers; their users' conversations remain completely isolated with zero data leakage

### Implementation for User Story 3

**Pydantic Schemas**:
- [ ] T062 [P] [US3] Create tenant schemas in backend/app/schemas/tenant.py (TenantCreate, TenantResponse, TenantUpdate)
- [ ] T063 [P] [US3] Create LLM config schemas in backend/app/schemas/llm.py (TenantLLMConfigCreate, TenantLLMConfigResponse with encrypted api_key)

**Security & Encryption**:
- [ ] T064 [US3] Implement API key encryption/decryption in backend/app/core/security.py (Fernet encryption for tenant_llm_configs.api_key)
- [ ] T065 [US3] Implement API key generation in backend/app/core/security.py (generate unique tenant API keys with ak_live_ prefix)

**API Endpoints**:
- [ ] T066 [P] [US3] Implement tenant registration endpoint in backend/app/api/v1/tenants.py (POST /tenants/register, generate API key, create default LLM config)
- [ ] T067 [P] [US3] Implement LLM config endpoints in backend/app/api/v1/llm_configs.py (GET /llm-configs, POST /llm-configs, PATCH /llm-configs/{id} with encrypted api_key handling)
- [ ] T068 [US3] Implement tenant isolation validation middleware in backend/app/api/deps.py (verify all queries include tenant_id filter)

**Frontend Admin Dashboard**:
- [ ] T069 [P] [US3] Create LLM config form in frontend/admin/src/components/LLMConfigForm.tsx (provider dropdown, api_key password input, base_url, default_model)
- [ ] T070 [US3] Create tenant settings page in frontend/admin/src/pages/Settings.tsx (display API key, manage LLM providers, regenerate API key button)

**Security Testing**:
- [ ] T071 [US3] Create tenant isolation integration test in backend/tests/integration/test_tenant_isolation.py (verify Tenant A cannot access Tenant B's agents, conversations, knowledge)
- [ ] T072 [US3] Create cache isolation test in backend/tests/integration/test_cache_isolation.py (verify Redis keys namespaced by tenant_id)

**Checkpoint**: Multi-tenant isolation verified; tenants can independently configure LLM credentials; security tests pass

---

## Phase 6: User Story 4 - Admin Manages Tools and Permissions (Priority: P3)

**Goal**: Tenant admins enable/disable tools, configure rate limits, set tool-specific parameters (allowed domains, credentials)

**Independent Test**: Admin enables "Search Knowledge" tool with specific rate limit, disables "HTTP Get" tool; agent can only use enabled tools with rate limits enforced

### Implementation for User Story 4

**Tool Permission Logic**:
- [ ] T073 [US4] Implement rate limiting in ToolLoader service backend/app/services/tool_loader.py (check tenant_tool_permissions.rate_limit, track calls in Redis with tenant:{tenant_id}:tool:{tool_id}:calls key)
- [ ] T074 [US4] Implement tool domain validation in HTTPGetTool backend/app/tools/http_get_tool.py (check allowed_domains from tool_configs.config JSONB)
- [ ] T075 [US4] Handle tool execution errors gracefully in AgentOrchestrator backend/app/services/orchestrator.py (catch rate limit errors, disabled tool errors, return user-friendly messages)

**API Endpoints**:
- [ ] T076 [P] [US4] Implement tool config endpoints in backend/app/api/v1/tools.py (GET /tools/{id}, PATCH /tools/{id}/config for updating config JSONB)
- [ ] T077 [P] [US4] Implement tool permission batch update in backend/app/api/v1/tools.py (POST /tools/permissions/batch to enable/disable multiple tools at once)

**Frontend Admin Dashboard**:
- [ ] T078 [P] [US4] Create ToolConfigModal component in frontend/admin/src/components/ToolConfigModal.tsx (edit tool config JSONB, allowed_domains array input, rate_limit number input)
- [ ] T079 [US4] Enhance ToolManager component in frontend/admin/src/components/ToolManager.tsx (edit config button, rate limit inline edit, batch enable/disable)

**Checkpoint**: Tool permissions and rate limits fully functional; admins can configure tool-specific settings

---

## Phase 7: User Story 5 - System Maintainer Monitors Platform Health (Priority: P3)

**Goal**: Analytics dashboard showing conversation volumes, response times, error rates, tool usage, LLM costs across all tenants

**Independent Test**: Maintainer opens analytics dashboard, sees 1,247 conversations today, 98.5% success rate, 1.2s avg response time, $45.32 LLM costs

### Implementation for User Story 5

**Analytics Models & Schemas**:
- [ ] T080 [P] [US5] Create analytics schemas in backend/app/schemas/analytics.py (ConversationStats, ToolUsageStats, LLMCostStats, ErrorLogEntry)
- [ ] T081 [US5] Implement analytics service in backend/app/services/analytics_service.py (aggregate conversation counts, calculate response times from message timestamps, sum LLM costs from metadata)

**API Endpoints**:
- [ ] T082 [P] [US5] Implement analytics endpoints in backend/app/api/v1/analytics.py (GET /analytics/conversations, GET /analytics/tool-usage, GET /analytics/llm-costs, GET /analytics/errors)
- [ ] T083 [P] [US5] Implement health check endpoint in backend/app/main.py (GET /health with database, Redis, ChromaDB status checks)

**Frontend Admin Dashboard**:
- [ ] T084 [P] [US5] Create Analytics component in frontend/admin/src/components/Analytics.tsx (conversation volume chart, response time line graph, success rate metric)
- [ ] T085 [P] [US5] Create ErrorLog component in frontend/admin/src/components/ErrorLog.tsx (table with timestamp, tenant_id, error_type, conversation_id, details)
- [ ] T086 [US5] Create Dashboard page in frontend/admin/src/pages/Dashboard.tsx (overview metrics, recent activity, system health status)
- [ ] T087 [US5] Implement date range filter in Analytics component (last 7 days, last 30 days, custom range)

**Logging & Monitoring**:
- [ ] T088 [P] [US5] Implement structured JSON logging in backend/app/utils/logging.py (include tenant_id, conversation_id, user_id in all log entries)
- [ ] T089 [P] [US5] Add LLM cost tracking in AgentOrchestrator backend/app/services/orchestrator.py (record tokens used, model pricing in message.metadata JSONB)

**Checkpoint**: Analytics dashboard functional; maintainers can monitor platform health and costs

---

## Phase 8: Knowledge Base (RAG) Integration - Cross-Story Feature

**Purpose**: Enable document upload, indexing, and retrieval for agents (supports US2: Admin uploads docs)

**Note**: RAG functionality is part of US2 (admin uploads docs) but benefits all conversations in US1

**Database Models**:
- [ ] T090 [P] Create KnowledgeDocument model in backend/app/models/knowledge.py (id, tenant_id FK, title, content, file_path, chroma_collection_id, is_indexed)
- [ ] T091 [P] Create FileUpload model in backend/app/models/knowledge.py (id, conversation_id FK, file_name, file_path, file_type, processed, extracted_text)

**Services**:
- [ ] T092 Implement KnowledgeService in backend/app/services/knowledge_service.py (ChromaDB initialization with tenant-isolated collections, document chunking, embedding generation)
- [ ] T093 Implement document processing in backend/app/utils/document_processing.py (PDF/DOCX text extraction using PyPDF2/python-docx, chunking with LangChain)
- [ ] T094 Enhance RAGTool in backend/app/tools/rag_tool.py (query ChromaDB, return top_k chunks with source citations)

**API Endpoints**:
- [ ] T095 [P] Implement knowledge upload endpoint in backend/app/api/v1/knowledge.py (POST /knowledge/upload with multipart/form-data, async background indexing)
- [ ] T096 [P] Implement knowledge management endpoints in backend/app/api/v1/knowledge.py (GET /knowledge/documents, DELETE /knowledge/documents/{id})

**Frontend Admin Dashboard**:
- [ ] T097 [P] Create KnowledgeUpload component in frontend/admin/src/components/KnowledgeUpload.tsx (drag-drop file upload, progress bar, indexing status)
- [ ] T098 Create Knowledge page in frontend/admin/src/pages/Knowledge.tsx (list documents, upload button, delete confirmation, indexing status badges)

**Checkpoint**: Knowledge base fully functional; admins can upload documents, agents can search and cite sources

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T099 [P] Create comprehensive README.md in repository root (project overview, setup instructions link to quickstart.md, architecture diagram)
- [ ] T100 [P] Implement error handling middleware in backend/app/api/middleware.py (catch all exceptions, return consistent JSON error responses)
- [ ] T101 [P] Add input validation to all Pydantic schemas (email regex, UUID format, string max lengths, JSONB schema validation)
- [ ] T102 [P] Implement CORS configuration in backend/app/main.py (allowed origins from env var, credentials support)
- [ ] T103 [P] Create OpenAPI documentation generation in backend/app/main.py (FastAPI /docs endpoint with detailed descriptions)
- [ ] T104 [P] Optimize database queries with indexes (verify GIN indexes on JSONB columns, B-tree indexes on tenant_id, foreign keys)
- [ ] T105 [P] Implement connection pooling in backend/app/core/database.py (SQLAlchemy pool_size, max_overflow settings)
- [ ] T106 [P] Add frontend loading states in all components (skeleton screens, spinners, disable buttons during API calls)
- [ ] T107 [P] Implement frontend error boundaries in frontend/admin/src/components/ErrorBoundary.tsx (catch React errors, show fallback UI)
- [ ] T108 [P] Add frontend toast notifications in frontend/admin/src/components/Notifications.tsx (success/error messages for API operations)
- [ ] T109 Run quickstart.md validation (verify all setup steps work end-to-end, update any outdated commands)
- [ ] T110 Create deployment documentation in docs/deployment.md (Docker production build, environment variables, scaling considerations)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-7)**: All depend on Foundational phase completion
  - User stories can proceed in parallel if staffed
  - Or sequentially in priority order: US1 (P1) → US2 (P2) → US3 (P2) → US4 (P3) → US5 (P3)
- **Knowledge Base (Phase 8)**: Can proceed in parallel with US2-US5 (depends on Foundational)
- **Polish (Phase 9)**: Depends on desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Depends on US1 models (reuses Tenant, AgentConfig, ToolConfig) - Can start during or after US1
- **User Story 3 (P2)**: Depends on US1 models (Tenant, TenantLLMConfig) - Can start during or after US1
- **User Story 4 (P3)**: Depends on US1 tool system (ToolLoader, TenantToolPermission) - Can start after US1
- **User Story 5 (P3)**: Independent data aggregation - Can start after Foundational, parallel with all other stories
- **Knowledge Base (Phase 8)**: Depends on US1 models (Conversation, Message) - Can start during US1

### Within Each User Story

- Database models before services
- Services before API endpoints
- API endpoints before frontend components
- Core implementation before integration

### Parallel Opportunities

- **Phase 1 (Setup)**: T003, T004, T005 can run in parallel (different tools/environments)
- **Phase 2 (Foundational)**: T010, T011 can run in parallel (different files)
- **US1 Models**: T018-T025 can all run in parallel (different model files)
- **US1 Schemas**: T026-T027 can run in parallel
- **US1 Tools**: T033, T034, T035 can run in parallel
- **US1 Endpoints**: T037, T038 can run in parallel (after T036 WebSocket)
- **US1 Frontend**: T040, T041, T042, T045 can run in parallel
- **US2 Schemas**: T048, T049, T050 can run in parallel
- **US2 Endpoints**: T051, T052 can run in parallel
- **US2 Frontend**: T054-T057 can run in parallel
- **US3 Schemas**: T062, T063 can run in parallel
- **US3 Endpoints**: T066, T067 can run in parallel
- **US3 Frontend**: T069 can start in parallel with T066-T067
- **US4 Endpoints**: T076, T077 can run in parallel
- **US4 Frontend**: T078 can start in parallel with T076-T077
- **US5 Schemas & Endpoints**: T080, T082, T083 can run in parallel
- **US5 Frontend**: T084, T085 can run in parallel
- **Phase 8 (Knowledge)**: T090, T091 can run in parallel; T095, T096, T097 can run in parallel
- **Phase 9 (Polish)**: T099-T108 can all run in parallel (different concerns)

---

## Parallel Example: User Story 1 (MVP)

```bash
# After Foundational phase complete, launch these tasks in parallel:

# Models (different files, no dependencies)
Task T018: "Create Tenant model in backend/app/models/tenant.py"
Task T019: "Create User model in backend/app/models/user.py"
Task T020: "Create Conversation model in backend/app/models/conversation.py"
Task T021: "Create Message model in backend/app/models/conversation.py"
Task T022: "Create AgentConfig model in backend/app/models/agent.py"
Task T023: "Create TenantLLMConfig model in backend/app/models/llm.py"
Task T024: "Create ToolConfig model in backend/app/models/tool.py"
Task T025: "Create TenantToolPermission model in backend/app/models/tool.py"

# After models complete, launch these in parallel:

# Schemas
Task T026: "Create conversation schemas in backend/app/schemas/conversation.py"
Task T027: "Create agent schemas in backend/app/schemas/agent.py"

# Tools
Task T033: "Create base tool interface in backend/app/tools/base.py"
Task T034: "Implement HTTPGetTool in backend/app/tools/http_get_tool.py"
Task T035: "Implement RAGTool in backend/app/tools/rag_tool.py"

# After services complete, launch these in parallel:

# API Endpoints (after T036 WebSocket)
Task T037: "Implement conversation endpoints in backend/app/api/v1/conversations.py"
Task T038: "Implement tenant endpoint in backend/app/api/v1/tenants.py"

# Frontend Widget Components
Task T040: "Create widget UI in frontend/widget/src/widget.ts"
Task T041: "Implement WebSocket client in frontend/widget/src/websocket.ts"
Task T042: "Implement localStorage session persistence in frontend/widget/src/storage.ts"
Task T045: "Create widget styles in frontend/widget/src/styles.css"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T008)
2. Complete Phase 2: Foundational (T009-T017) - **CRITICAL - blocks all stories**
3. Complete Phase 3: User Story 1 (T018-T047)
4. **STOP and VALIDATE**:
   - Embed widget on test page
   - Send message "What is the debt for MST 0123456789?"
   - Verify agent responds using get_debt_by_mst tool
   - Refresh page, verify conversation persists
5. Demo/deploy MVP if ready

**Estimated Tasks for MVP**: 47 tasks (T001-T047)

### Incremental Delivery

1. **Foundation** (T001-T017) → Database ready, API framework initialized
2. **MVP** (T018-T047) → Widget embedded, users can chat with agents (US1 complete)
3. **Admin Dashboard** (T048-T061) → Admins can configure agents without code (US2 complete)
4. **Multi-Tenancy** (T062-T072) → Tenant isolation verified, LLM credentials managed (US3 complete)
5. **Tool Management** (T073-T079) → Fine-grained tool control, rate limiting (US4 complete)
6. **Analytics** (T080-T089) → Platform health monitoring, cost tracking (US5 complete)
7. **Knowledge Base** (T090-T098) → Document upload, RAG search (Phase 8 complete)
8. **Polish** (T099-T110) → Production-ready deployment (Phase 9 complete)

Each increment adds value without breaking previous stories.

### Parallel Team Strategy

With multiple developers:

1. **Team completes Setup + Foundational together** (T001-T017)
2. **Once Foundational is done**:
   - **Developer A**: User Story 1 (T018-T047) - Widget + core agent orchestration
   - **Developer B**: User Story 2 (T048-T061) - Admin dashboard (depends on US1 models completing first)
   - **Developer C**: User Story 3 (T062-T072) - Multi-tenancy security (depends on US1 models completing first)
3. **After US1-US3 complete**:
   - **Developer A**: User Story 4 (T073-T079) - Tool management
   - **Developer B**: User Story 5 (T080-T089) - Analytics
   - **Developer C**: Phase 8 (T090-T098) - Knowledge base
4. **Final sprint**: All developers on Phase 9 polish tasks (can be parallelized)

---

## Notes

- **[P]** tasks = different files, no dependencies - can run in parallel
- **[Story]** label maps task to specific user story for traceability (US1, US2, US3, US4, US5)
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- **Tests are NOT included** unless explicitly requested in spec (no test tasks generated)
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

**Total Tasks**: 110 tasks
- Phase 1 (Setup): 8 tasks
- Phase 2 (Foundational): 9 tasks
- Phase 3 (US1 - P1): 30 tasks
- Phase 4 (US2 - P2): 14 tasks
- Phase 5 (US3 - P2): 11 tasks
- Phase 6 (US4 - P3): 7 tasks
- Phase 7 (US5 - P3): 10 tasks
- Phase 8 (Knowledge Base): 9 tasks
- Phase 9 (Polish): 12 tasks

**Parallel Opportunities**: 62 tasks marked [P] can run in parallel within their phase
**MVP Scope**: T001-T047 (47 tasks) delivers functional widget with agent conversations
