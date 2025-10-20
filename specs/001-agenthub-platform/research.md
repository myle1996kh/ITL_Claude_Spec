# Research Findings: AgentHub Technical Stack

**Feature**: AgentHub Multi-Tenant AI Agent Platform
**Date**: 2025-10-20
**Purpose**: Technical research and decision rationale for architecture, frameworks, and patterns

## Executive Summary

This document consolidates research findings for AgentHub's technical stack, covering async database patterns, LangChain orchestration, multi-tenancy isolation, caching strategies, and real-time communication. All decisions align with the constitution's five core principles: Configuration Over Code, Multi-Tenant Isolation, Async-First Architecture, Modular Tool System, and LangChain Orchestration.

---

## 1. Async Database Architecture with SQLAlchemy 2.0

### Decision

Use **SQLAlchemy 2.0+ async mode** with `asyncpg` driver for all PostgreSQL operations.

### Rationale

- **Async-First Compliance**: SQLAlchemy 2.0 provides native `AsyncEngine` and `AsyncSession` eliminating blocking I/O
- **Performance**: async database queries prevent thread blocking during I/O waits, critical for 1,000+ concurrent conversations
- **Ecosystem Maturity**: SQLAlchemy 2.0 is production-ready with extensive LangChain integration (`PostgresChatMessageHistory` supports async)
- **Type Safety**: Pydantic v2 integration provides runtime validation for ORM models

### Implementation Pattern

```python
# app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

DATABASE_URL = "postgresql+asyncpg://user:password@localhost/agenthub"

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Usage in API endpoints
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| SQLAlchemy 1.4 (sync) | Blocks threads during I/O; violates Async-First principle |
| Tortoise ORM | Less mature ecosystem; limited LangChain integration |
| Raw asyncpg | No ORM abstraction; excessive boilerplate for relationships |

---

## 2. Multi-Tenant Data Isolation Strategy

### Decision

Enforce tenant isolation via **row-level `tenant_id` filtering** in all SQLAlchemy queries with API-level authentication extracting tenant context.

### Rationale

- **Security**: Every query explicitly filters by `tenant_id`; prevents accidental cross-tenant access
- **Auditability**: Tenant context visible in query logs and error traces
- **Performance**: B-tree indexes on `tenant_id` enable efficient query plans (vs. schema-per-tenant overhead)
- **Simplicity**: Single database schema simplifies migrations and backups vs. separate schemas per tenant

### Implementation Pattern

```python
# app/api/deps.py (Dependency injection)
from fastapi import Header, HTTPException
from app.models.tenant import Tenant

async def get_current_tenant(x_api_key: str = Header()) -> str:
    # Validate API key and extract tenant_id
    tenant = await Tenant.get_by_api_key(x_api_key)
    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return tenant.id

# Usage in endpoint
@router.get("/agents")
async def list_agents(
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(get_current_tenant)
):
    result = await db.execute(
        select(AgentConfig).filter(AgentConfig.tenant_id == tenant_id)
    )
    return result.scalars().all()
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Schema-per-tenant | Migration complexity; PostgreSQL connection limits; difficult cross-tenant analytics |
| Database-per-tenant | Operational overhead; backup/restore complexity; no shared resource optimization |
| Application-level only (no DB filter) | High risk of data leakage bugs; not auditable; violates NON-NEGOTIABLE principle |

---

## 3. LangChain + LangGraph Orchestration

### Decision

Use **LangChain 0.3+ with LangGraph** for agent workflows; tools via `BaseTool`/`StructuredTool`; memory via `PostgresChatMessageHistory` + Redis cache.

### Rationale

- **Constitution Compliance**: LangChain Orchestration is Principle V (NON-NEGOTIABLE after Multi-Tenant Isolation)
- **Mature Ecosystem**: LangChain handles LLM provider abstraction (OpenAI, Gemini, OpenRouter), tool execution, memory management
- **LangGraph Benefits**: Declarative state machine definition; visualization support; easier debugging than custom FSMs
- **Memory Integration**: `PostgresChatMessageHistory` provides async database storage; Redis caching layer reduces latency

### Implementation Pattern

```python
# app/services/orchestrator.py
from langchain.chat_models import ChatOpenAI
from langchain.memory import PostgresChatMessageHistory
from langchain.agents import AgentExecutor, create_react_agent
from langgraph.graph import StateGraph

class AgentOrchestrator:
    def __init__(self, agent_config: AgentConfig, tools: list[BaseTool]):
        self.llm = ChatOpenAI(model=agent_config.llm_model, temperature=agent_config.temperature)
        self.tools = tools
        self.memory = PostgresChatMessageHistory(
            connection_string=DATABASE_URL,
            session_id=f"agent_{agent_config.id}"
        )

    async def run(self, user_message: str, conversation_id: str) -> str:
        # LangGraph state machine execution
        graph = self._build_graph()
        result = await graph.ainvoke({"input": user_message, "conversation_id": conversation_id})
        return result["output"]
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Custom FSM (finite state machine) | Violates LangChain Orchestration principle; reinvents LangGraph |
| OpenAI Assistants API | Vendor lock-in; no multi-provider support; less control over tool execution |
| AutoGPT/BabyAGI | Heavyweight; over-engineered for conversational agents; poor tenant isolation |

---

## 4. Redis Caching Strategy

### Decision

Use **Redis 7.x** for agent caching (1h TTL), conversation state (session-based), and rate limiting with tenant-namespaced keys.

### Rationale

- **Performance**: Agent initialization from DB+LLM provider setup is expensive (~500ms); Redis cache reduces to <10ms
- **Scalability**: Conversation state in Redis supports horizontal scaling (multiple FastAPI instances)
- **Multi-Tenancy**: Key namespacing (`tenant:{tenant_id}:agent:{agent_id}`) prevents cross-tenant cache pollution
- **TTL Management**: Automatic expiration (1h for agents) prevents stale configuration

### Implementation Pattern

```python
# app/core/cache.py
import redis.asyncio as aioredis
import json

redis_client = aioredis.from_url("redis://localhost:6379", decode_responses=True)

async def get_cached_agent(tenant_id: str, agent_id: str):
    key = f"tenant:{tenant_id}:agent:{agent_id}"
    cached = await redis_client.get(key)
    if cached:
        return json.loads(cached)
    return None

async def set_cached_agent(tenant_id: str, agent_id: str, agent_data: dict, ttl: int = 3600):
    key = f"tenant:{tenant_id}:agent:{agent_id}"
    await redis_client.setex(key, ttl, json.dumps(agent_data))
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| No caching | Unacceptable latency (~500ms per message for agent init); violates performance goals |
| In-memory (Python dict) | Lost on process restart; doesn't scale horizontally; no TTL management |
| Memcached | Less feature-rich than Redis (no sorted sets for rate limiting, no pub/sub for WebSocket) |

---

## 5. ChromaDB for Vector Storage (RAG)

### Decision

Use **ChromaDB** (open-source vector database) for knowledge base embeddings with tenant-isolated collections.

### Rationale

- **Simplicity**: Embeddable (no separate server required for MVP); Python-native API
- **Multi-Tenancy**: Collections can be namespaced per tenant (`tenant_{tenant_id}_knowledge`)
- **LangChain Integration**: Native support via `Chroma` vectorstore class
- **Cost**: Free and open-source; no per-query pricing like Pinecone/Weaviate

### Implementation Pattern

```python
# app/services/knowledge_service.py
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings

class KnowledgeService:
    def __init__(self, tenant_id: str):
        self.embeddings = OpenAIEmbeddings()
        self.collection_name = f"tenant_{tenant_id}_knowledge"
        self.vectorstore = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory="./chroma_db"
        )

    async def index_document(self, doc_id: str, chunks: list[str]):
        self.vectorstore.add_texts(chunks, metadatas=[{"doc_id": doc_id}])

    async def search(self, query: str, top_k: int = 5):
        return self.vectorstore.similarity_search(query, k=top_k)
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Pinecone | Paid service; vendor lock-in; overkill for MVP scale (<1M vectors) |
| Weaviate | Requires separate server; more complex setup than ChromaDB |
| pgvector (PostgreSQL extension) | Immature ecosystem; limited LangChain integration; slower than specialized vector DBs |

---

## 6. WebSocket Protocol for Real-Time Chat

### Decision

Use **FastAPI WebSocket** with JSON message protocol for real-time agent responses; fallback to Server-Sent Events (SSE) if WebSocket unavailable.

### Rationale

- **Bidirectionality**: WebSocket supports streaming LLM responses (token-by-token rendering)
- **Low Latency**: Persistent connection eliminates HTTP request overhead
- **FastAPI Native**: Built-in WebSocket support with async handling
- **Compatibility**: SSE fallback for restrictive corporate firewalls

### Implementation Pattern

```python
# app/api/v1/chat.py
from fastapi import WebSocket, WebSocketDisconnect

@router.websocket("/ws/chat/{conversation_id}")
async def chat_websocket(
    websocket: WebSocket,
    conversation_id: str,
    tenant_id: str = Depends(get_current_tenant)
):
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_text()
            async for token in agent_orchestrator.stream(message, conversation_id):
                await websocket.send_json({"type": "token", "content": token})
            await websocket.send_json({"type": "done"})
    except WebSocketDisconnect:
        pass
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| HTTP polling | Inefficient; high latency; increased server load |
| Server-Sent Events (SSE) only | No client-to-server messaging without separate HTTP POST; less interactive |
| gRPC | Overkill for browser clients; requires code generation; WebSocket simpler for web widgets |

---

## 7. Alembic Migration Strategy

### Decision

Use **Alembic** for database schema migrations with single `init_base_schema` revision creating all 10 tables; tenant_id indexes on all tenant-scoped tables.

### Rationale

- **SQLAlchemy Integration**: Official migration tool for SQLAlchemy; automatic migration generation from models
- **Version Control**: Migrations tracked in git; reproducible across environments
- **Async Support**: Alembic async mode compatible with `AsyncEngine`

### Implementation Pattern

```python
# alembic/versions/001_init_base_schema.py
def upgrade():
    # Tenants table
    op.create_table(
        'tenants',
        sa.Column('id', sa.UUID, primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('domain', sa.String(255)),
        sa.Column('api_key', sa.String(255), unique=True, nullable=False),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('settings', sa.JSON),
        sa.Column('created_at', sa.TIMESTAMP, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP, server_default=sa.text('now()'))
    )
    op.create_index('idx_tenants_api_key', 'tenants', ['api_key'])

    # Agent configs table
    op.create_table(
        'agent_configs',
        sa.Column('id', sa.UUID, primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', sa.UUID, sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('llm_provider', sa.String(50)),
        sa.Column('llm_model', sa.String(100)),
        sa.Column('system_prompt', sa.Text),
        sa.Column('memory_config', sa.JSON),
        # ... other columns
    )
    op.create_index('idx_agent_configs_tenant_id', 'agent_configs', ['tenant_id'])
    # ... remaining 8 tables
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Manual SQL scripts | No version tracking; error-prone; difficult rollback |
| Django migrations | Requires Django ORM; incompatible with FastAPI/SQLAlchemy |
| SQLAlchemy-migrate | Deprecated; Alembic is the official successor |

---

## 8. Pydantic v2 for API Validation

### Decision

Use **Pydantic v2** for request/response schemas, configuration management (`BaseSettings`), and tool input validation.

### Rationale

- **Performance**: Pydantic v2 is 5-17x faster than v1 (Rust core)
- **Type Safety**: Runtime validation prevents invalid data reaching business logic
- **FastAPI Integration**: Native support for Pydantic models as request/response schemas
- **Configuration**: `BaseSettings` loads environment variables with type validation

### Implementation Pattern

```python
# app/schemas/agent.py
from pydantic import BaseModel, Field, UUID4

class AgentConfigCreate(BaseModel):
    name: str = Field(..., max_length=255)
    llm_provider: str = Field(..., pattern="^(openai|gemini|openrouter)$")
    llm_model: str
    system_prompt: str
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    memory_config: dict = Field(default_factory=dict)

class AgentConfigResponse(BaseModel):
    id: UUID4
    tenant_id: UUID4
    name: str
    llm_provider: str
    created_at: datetime

    class Config:
        from_attributes = True  # Pydantic v2 ORM mode
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Marshmallow | Less performant; not FastAPI-native; requires manual integration |
| Cerberus | Limited type support; no nested model validation |
| Manual validation | Error-prone; inconsistent; no automatic OpenAPI generation |

---

## 9. Seed Data Strategy

### Decision

Create `scripts/seed_db.py` to populate Demo Tenant + AgentDebt agent + initial tools (HTTPGetTool, RAGTool) for development/testing.

### Rationale

- **Developer Experience**: Immediate functional environment after `python scripts/seed_db.py`
- **Testing**: Consistent baseline for integration tests
- **Documentation**: Seed script serves as example of agent/tool configuration

### Seed Data Specification

**Demo Tenant**:
```python
{
    "name": "Demo Company",
    "domain": "demo.agenthub.example",
    "api_key": "demo_key_12345",  # For development only
    "is_active": True,
    "settings": {
        "max_agents": 5,
        "max_conversations_per_day": 1000
    }
}
```

**AgentDebt Agent**:
```python
{
    "tenant_id": "<demo_tenant_id>",
    "name": "AgentDebt",
    "description": "Handles customer debt lookups by MST or salesperson",
    "llm_provider": "openai",
    "llm_model": "gpt-4o-mini",
    "system_prompt": "You are a financial assistant that helps users check outstanding debts. Use the available tools to look up debt information by MST (tax code) or salesperson name.",
    "temperature": 0.7,
    "max_tokens": 2000,
    "memory_config": {
        "type": "buffer",
        "max_messages": 10
    },
    "tool_ids": ["<get_debt_by_mst_id>", "<get_debt_by_salesman_id>"],
    "is_active": True
}
```

**Initial Tools**:
1. **get_debt_by_mst** (HTTPGetTool):
```python
{
    "tool_name": "get_debt_by_mst",
    "tool_class": "HTTPGetTool",
    "display_name": "Get Debt by MST",
    "description": "Retrieves customer debt information using MST (tax identification number)",
    "input_schema": {
        "type": "object",
        "properties": {
            "mst": {"type": "string", "description": "Customer tax ID (MST)"}
        },
        "required": ["mst"]
    },
    "config": {
        "base_url": "https://api.example.com/debt",
        "endpoint": "/by-mst/{mst}",
        "method": "GET",
        "headers": {"Authorization": "Bearer {api_key}"}
    }
}
```

2. **get_debt_by_salesman** (HTTPGetTool):
```python
{
    "tool_name": "get_debt_by_salesman",
    "tool_class": "HTTPGetTool",
    "display_name": "Get Debt by Salesperson",
    "description": "Retrieves debt information for customers assigned to a specific salesperson",
    "input_schema": {
        "type": "object",
        "properties": {
            "salesman_id": {"type": "string", "description": "Salesperson identifier"}
        },
        "required": ["salesman_id"]
    },
    "config": {
        "base_url": "https://api.example.com/debt",
        "endpoint": "/by-salesman/{salesman_id}",
        "method": "GET"
    }
}
```

3. **search_knowledge** (RAGTool):
```python
{
    "tool_name": "search_knowledge",
    "tool_class": "RAGTool",
    "display_name": "Search Knowledge Base",
    "description": "Searches uploaded documents for relevant information",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"}
        },
        "required": ["query"]
    },
    "config": {
        "top_k": 5,
        "score_threshold": 0.7
    }
}
```

---

## 10. Development Environment Setup

### Decision

Use **Docker Compose** for local development with PostgreSQL, Redis, and backend services; `.env` file for configuration secrets.

### Rationale

- **Consistency**: Same environment across all developers; matches production
- **Isolation**: Containerized services don't pollute local system
- **Simplicity**: `docker-compose up` starts all dependencies

### Docker Compose Configuration

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: agenthub
      POSTGRES_USER: agenthub
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - ./backend:/app
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://agenthub:dev_password@postgres/agenthub
      REDIS_URL: redis://redis:6379
    depends_on:
      - postgres
      - redis

volumes:
  postgres_data:
  redis_data:
```

### Alternatives Considered

| Alternative | Reason Rejected |
|-------------|----------------|
| Local PostgreSQL/Redis install | Inconsistent versions; difficult cleanup; pollutes local system |
| Vagrant | Heavier than Docker; slower startup; less common in Python ecosystem |
| Cloud dev environments | Cost; requires internet; slower iteration cycle |

---

## Summary of Key Decisions

| Decision Area | Selected Technology | Primary Rationale |
|--------------|---------------------|-------------------|
| Database ORM | SQLAlchemy 2.0 async | Async-first compliance; mature ecosystem |
| Multi-Tenancy | Row-level tenant_id filtering | Security; auditability; NON-NEGOTIABLE principle |
| Agent Orchestration | LangChain 0.3 + LangGraph | Constitution Principle V; ecosystem maturity |
| Caching | Redis 7.x | Performance (agent init: 500ms → 10ms); horizontal scaling |
| Vector Store | ChromaDB | Simplicity; free; LangChain integration |
| Real-Time Comms | FastAPI WebSocket | Low latency; bidirectional; streaming support |
| Migrations | Alembic | SQLAlchemy integration; version control |
| Validation | Pydantic v2 | Performance (5-17x faster); FastAPI native |
| Development Env | Docker Compose | Consistency; isolation; simplicity |

All decisions verified against constitution principles. No conflicts detected. Ready for Phase 1 (Design & Contracts).
