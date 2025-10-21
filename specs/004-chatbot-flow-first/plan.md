# Implementation Plan: Chatbot Flow First

**Feature**: End-to-End Chatbot Message Flow
**Priority**: P0 - Critical Path
**Approach**: Flow-first, defer admin UI

---

## 🎯 Goal

Establish a **complete working message pipeline** for the chatbot before building admin dashboards or multi-tenant UI.

**Message Flow**:
```
Frontend Widget → /chat API → Router → AgentOrchestrator → ToolLoader → Tool Execution → LLM Response → Message Storage → Widget
```

**Success Criteria**:
- ✅ Seeded demo tenant can send messages
- ✅ Correct agent is loaded and executes
- ✅ Tools execute successfully and return data
- ✅ Frontend widget receives and displays responses
- ✅ Full conversation history persists

---

## 🧩 Scope

### ✅ In Scope (Chatbot Flow)
- Chat API endpoint (POST /chat or WebSocket)
- Agent routing and orchestration
- Tool execution (Debt, Shipment, OCR, Analysis)
- LLM integration (OpenRouter GPT-4o-mini)
- Message persistence (PostgreSQL + Redis)
- Frontend widget (test UI only)
- Demo data seeding

### ❌ Out of Scope (Deferred)
- Admin dashboard
- Tenant CRUD UI
- User registration
- Advanced analytics
- Knowledge base upload UI
- Multi-tenant management UI

---

## 🏗️ Technical Architecture

### Technology Stack

**Backend**:
- FastAPI (async)
- LangChain + LangGraph (agent orchestration)
- SQLAlchemy 2.0 (async ORM)
- PostgreSQL 15 (data storage)
- Redis 7 (caching)
- OpenRouter API (LLM provider)

**Frontend Widget**:
- Vanilla JavaScript or React (minimal)
- WebSocket or HTTP polling
- Markdown rendering for responses

**Tools**:
- HTTPGetTool (API calls)
- RAGTool (ChromaDB search)
- OCRTool (Tesseract/GPT-4V)
- DataAnalyzer (LLM-based)

---

## 🤖 Agents Configuration

### Agent 1: Debt Assistant
**Purpose**: Retrieve financial/debt data from accounting API

**Tools**:
- `get_customer_debt_by_mst`
  - Endpoint: `GET /api/v1/vi/AccountReceivable/GetReceivableByTaxCode/{tax_code}`
  - Auth: Bearer token

- `get_salesman_debt`
  - Endpoint: `GET /api/v1/vi/AccountReceivable/GetReceivableBySalesman/{salesman}`
  - Auth: Bearer token

**Base URL**: `https://uat-accounting-api-efms.logtechub.com`

**System Prompt**:
```
You are AgentDebt, a helpful financial assistant specializing in debt and receivables information.

Your capabilities:
- Retrieve customer debt by tax code (MST)
- Get salesman receivables data
- Provide clear financial summaries

Guidelines:
- Always confirm tax codes or salesman names before querying
- Format currency amounts clearly (VND)
- Highlight overdue amounts
- Be professional and accurate
```

---

### Agent 2: Shipment Tracker
**Purpose**: Fetch shipment/delivery status

**Tools**:
- `get_shipment_status`
  - Endpoint: `GET /api/v1/shipment/{tracking_number}`
  - Returns: status, location, ETA

**System Prompt**:
```
You are AgentShipment, a logistics assistant helping users track shipments.

Your capabilities:
- Check shipment status by tracking number
- Provide delivery estimates
- Explain shipment delays

Guidelines:
- Validate tracking number format
- Provide current location and next steps
- Be clear about delivery timelines
```

---

### Agent 3: OCR Extractor
**Purpose**: Extract text from uploaded images or PDFs

**Tools**:
- `ocr_extract_text`
  - Input: file path
  - Output: extracted text
  - Engine: Tesseract OCR or GPT-4 Vision API

**System Prompt**:
```
You are AgentOCR, an intelligent document processing assistant.

Your capabilities:
- Extract text from images and PDFs
- Identify key information (dates, amounts, names)
- Summarize document contents

Guidelines:
- Confirm file type before processing
- Report confidence levels for extractions
- Handle multi-language documents
```

---

### Agent 4: Data Analyzer
**Purpose**: Generate insights or summaries from prior results

**Tools**:
- `rag_search` (ChromaDB knowledge base)
- `data_analyzer` (LLM-based analysis)

**System Prompt**:
```
You are AgentAnalysis, a data insights specialist.

Your capabilities:
- Analyze patterns in previous query results
- Search knowledge base for context
- Generate actionable insights

Guidelines:
- Always check if sufficient data is available
- If no context exists, ask user to query data first
- Provide clear, actionable recommendations
- Cite sources when using RAG
```

**Fallback Response**:
```
"I don't have enough context yet. Please query some data first (e.g., check debt or shipment status), then I can analyze the results for you."
```

---

## 🔧 Implementation Components

### 1. Chat API Endpoint

**Option A: HTTP Endpoint** (Simpler)
```python
@router.post("/chat")
async def chat(
    request: ChatRequest,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    # Load agent based on message content
    agent = await agent_router.select_agent(request.message, tenant.id)

    # Orchestrate conversation
    response = await orchestrator.process_message(
        agent=agent,
        message=request.message,
        session_id=request.session_id,
        tenant_id=tenant.id
    )

    return ChatResponse(
        message=response.content,
        agent_name=agent.name,
        tool_calls=response.tool_calls,
        session_id=request.session_id
    )
```

**Option B: WebSocket** (Real-time streaming)
```python
@router.websocket("/ws/{session_id}")
async def chat_websocket(
    websocket: WebSocket,
    session_id: str,
    api_key: str = Query(...)
):
    await websocket.accept()

    async for message in orchestrator.stream_response(
        message=user_message,
        session_id=session_id
    ):
        await websocket.send_json({
            "type": "token",
            "content": message
        })
```

---

### 2. Agent Router

**Rule-Based Routing** (Simple for MVP):

```python
class AgentRouter:
    async def select_agent(
        self,
        message: str,
        tenant_id: str
    ) -> AgentConfig:
        """Select agent based on message keywords"""

        keywords = {
            "debt": "AgentDebt",
            "receivable": "AgentDebt",
            "payment": "AgentDebt",
            "shipment": "AgentShipment",
            "tracking": "AgentShipment",
            "delivery": "AgentShipment",
            "ocr": "AgentOCR",
            "extract": "AgentOCR",
            "scan": "AgentOCR",
            "analyze": "AgentAnalysis",
            "insight": "AgentAnalysis",
            "summary": "AgentAnalysis"
        }

        # Check keywords
        message_lower = message.lower()
        for keyword, agent_name in keywords.items():
            if keyword in message_lower:
                return await self.load_agent(tenant_id, agent_name)

        # Default to Debt agent
        return await self.load_agent(tenant_id, "AgentDebt")
```

---

### 3. Agent Orchestrator

**Using LangGraph State Machine**:

```python
class AgentOrchestrator:
    def __init__(self):
        self.llm_factory = LLMFactory()
        self.tool_loader = ToolLoader()
        self.memory_service = MemoryService()

    async def process_message(
        self,
        agent: AgentConfig,
        message: str,
        session_id: str,
        tenant_id: str
    ) -> AgentResponse:
        # Load LLM
        llm = await self.llm_factory.get_llm(
            provider=agent.llm_provider,
            model=agent.llm_model,
            tenant_id=tenant_id
        )

        # Load tools
        tools = await self.tool_loader.load_tools(
            tool_ids=agent.tool_ids,
            tenant_id=tenant_id
        )

        # Load conversation history
        memory = await self.memory_service.get_history(
            session_id=session_id,
            tenant_id=tenant_id
        )

        # Create LangGraph agent
        graph = create_react_agent(
            llm=llm,
            tools=tools,
            state_modifier=agent.system_prompt
        )

        # Execute
        result = await graph.ainvoke({
            "messages": [
                *memory.messages,
                HumanMessage(content=message)
            ]
        })

        # Save to history
        await self.memory_service.save_message(
            session_id=session_id,
            message=result["messages"][-1]
        )

        return AgentResponse(
            content=result["messages"][-1].content,
            tool_calls=result.get("tool_calls", [])
        )
```

---

### 4. Tool Loader

```python
class ToolLoader:
    def __init__(self):
        self.cache = Redis()
        self.db = AsyncSessionLocal()

    async def load_tools(
        self,
        tool_ids: List[str],
        tenant_id: str
    ) -> List[BaseTool]:
        """Load and initialize tools from database"""

        tools = []

        for tool_id in tool_ids:
            # Check cache first
            cached = await self.cache.get(f"tool:{tool_id}")
            if cached:
                tools.append(self._deserialize_tool(cached))
                continue

            # Load from DB
            tool_config = await self.db.get(ToolConfig, tool_id)

            # Check tenant permission
            permission = await self.db.execute(
                select(TenantToolPermission).where(
                    TenantToolPermission.tenant_id == tenant_id,
                    TenantToolPermission.tool_id == tool_id,
                    TenantToolPermission.is_enabled == True
                )
            )

            if not permission.scalar_one_or_none():
                continue  # Skip disabled tools

            # Initialize tool
            if tool_config.tool_type == "http_get":
                tool = HTTPGetTool(
                    name=tool_config.name,
                    config=tool_config.config,
                    input_schema=tool_config.input_schema
                )
            elif tool_config.tool_type == "rag":
                tool = RAGTool(
                    name=tool_config.name,
                    config=tool_config.config
                )
            # ... other tool types

            # Cache for 1 hour
            await self.cache.setex(
                f"tool:{tool_id}",
                3600,
                self._serialize_tool(tool)
            )

            tools.append(tool)

        return tools
```

---

### 5. Message Storage

**PostgreSQL Schema** (already exists):
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id),
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    tool_calls JSONB,
    tool_call_id VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Redis Cache Structure**:
```
Key: session:{session_id}:messages
Value: JSON array of recent messages (max 20)
TTL: 1 hour
```

---

### 6. Frontend Widget (Test UI)

**Simple React Component**:

```tsx
import React, { useState } from 'react';

export function ChatWidget({ apiKey }: { apiKey: string }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sessionId] = useState(() => crypto.randomUUID());

  const sendMessage = async () => {
    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: input }]);

    // Call API
    const response = await fetch('http://localhost:8000/v1/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': apiKey
      },
      body: JSON.stringify({
        message: input,
        session_id: sessionId
      })
    });

    const data = await response.json();

    // Add assistant response
    setMessages(prev => [...prev, {
      role: 'assistant',
      content: data.message,
      agent: data.agent_name,
      tools: data.tool_calls
    }]);

    setInput('');
  };

  return (
    <div className="chat-widget">
      <div className="messages">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <strong>{msg.role === 'user' ? 'You' : msg.agent}:</strong>
            <p>{msg.content}</p>
            {msg.tools && (
              <details>
                <summary>Tools used: {msg.tools.length}</summary>
                <pre>{JSON.stringify(msg.tools, null, 2)}</pre>
              </details>
            )}
          </div>
        ))}
      </div>
      <div className="input">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyPress={e => e.key === 'Enter' && sendMessage()}
          placeholder="Ask me anything..."
        />
        <button onClick={sendMessage}>Send</button>
      </div>
    </div>
  );
}
```

---

## 📊 Database Seeding

```sql
-- Demo tenant
INSERT INTO tenants (id, name, api_key, is_active)
VALUES (
  gen_random_uuid(),
  'Demo Tenant',
  'demo_key_chatbot_test',
  true
);

-- LLM config (OpenRouter)
INSERT INTO tenant_llm_configs (tenant_id, provider, api_key, base_url, default_model)
VALUES (
  (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
  'openrouter',
  'YOUR_OPENROUTER_KEY',
  'https://openrouter.ai/api/v1',
  'openai/gpt-4o-mini'
);

-- Agent configs
INSERT INTO agent_configs (tenant_id, name, llm_provider, llm_model, system_prompt, tool_ids)
VALUES
  (
    (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
    'AgentDebt',
    'openrouter',
    'openai/gpt-4o-mini',
    'You are AgentDebt, a helpful financial assistant...',
    '["tool_debt_mst_id", "tool_debt_salesman_id"]'::jsonb
  ),
  (
    (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
    'AgentShipment',
    'openrouter',
    'openai/gpt-4o-mini',
    'You are AgentShipment, a logistics assistant...',
    '["tool_shipment_id"]'::jsonb
  ),
  (
    (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
    'AgentOCR',
    'openrouter',
    'openai/gpt-4o-mini',
    'You are AgentOCR, a document processing assistant...',
    '["tool_ocr_id"]'::jsonb
  ),
  (
    (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
    'AgentAnalysis',
    'openrouter',
    'openai/gpt-4o-mini',
    'You are AgentAnalysis, a data insights specialist...',
    '["tool_rag_id", "tool_analyzer_id"]'::jsonb
  );

-- Tool configs
INSERT INTO tool_configs (name, description, tool_type, input_schema, config)
VALUES
  (
    'get_customer_debt_by_mst',
    'Retrieve customer debt by tax code (MST)',
    'http_get',
    '{"type": "object", "properties": {"tax_code": {"type": "string"}}, "required": ["tax_code"]}'::jsonb,
    '{
      "base_url": "https://uat-accounting-api-efms.logtechub.com",
      "endpoint": "/api/v1/vi/AccountReceivable/GetReceivableByTaxCode/{tax_code}",
      "auth_type": "bearer",
      "headers": {}
    }'::jsonb
  ),
  (
    'get_salesman_debt',
    'Get receivables by salesman',
    'http_get',
    '{"type": "object", "properties": {"salesman": {"type": "string"}}, "required": ["salesman"]}'::jsonb,
    '{
      "base_url": "https://uat-accounting-api-efms.logtechub.com",
      "endpoint": "/api/v1/vi/AccountReceivable/GetReceivableBySalesman/{salesman}",
      "auth_type": "bearer"
    }'::jsonb
  ),
  (
    'get_shipment_status',
    'Check shipment status by tracking number',
    'http_get',
    '{"type": "object", "properties": {"tracking_number": {"type": "string"}}, "required": ["tracking_number"]}'::jsonb,
    '{
      "base_url": "https://api.shipment-service.com",
      "endpoint": "/api/v1/shipment/{tracking_number}"
    }'::jsonb
  ),
  (
    'ocr_extract_text',
    'Extract text from images or PDFs',
    'python',
    '{"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]}'::jsonb,
    '{"engine": "tesseract"}'::jsonb
  ),
  (
    'rag_search',
    'Search knowledge base',
    'rag',
    '{"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}'::jsonb,
    '{"collection_name": "demo_knowledge", "top_k": 5}'::jsonb
  ),
  (
    'data_analyzer',
    'Analyze data patterns',
    'llm',
    '{"type": "object", "properties": {"context": {"type": "string"}}, "required": ["context"]}'::jsonb,
    '{}'::jsonb
  );

-- Grant all tools to demo tenant
INSERT INTO tenant_tool_permissions (tenant_id, tool_id, is_enabled, rate_limit)
SELECT
  (SELECT id FROM tenants WHERE api_key = 'demo_key_chatbot_test'),
  id,
  true,
  120
FROM tool_configs;
```

---

## ⚡ Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| API latency (P95) | <2.5s | End-to-end chat response |
| Redis cache hit rate | >90% | Tool and agent loads |
| Agent load time (cached) | <100ms | From Redis |
| Tool execution time | <700ms | HTTP tool calls |
| LLM response time | <1.5s | First token |
| Message persistence | <50ms | PostgreSQL write |

---

## ✅ Success Criteria

### Functional Requirements
- ✅ Chatbot responds using seeded demo data (no admin UI needed)
- ✅ All 4 agents (Debt, Shipment, OCR, Analysis) executable
- ✅ Tools execute successfully via ToolLoader
- ✅ Frontend widget connects and receives responses
- ✅ OpenRouter GPT-4o-mini responds correctly
- ✅ Missing data handled gracefully (no crashes)
- ✅ Conversation history persists across sessions

### Technical Requirements
- ✅ WebSocket or HTTP API working
- ✅ Redis caching functional
- ✅ PostgreSQL message storage
- ✅ LangGraph state machine operational
- ✅ Error handling for tool failures
- ✅ Logging for debugging

### Testing Requirements
- ✅ Manual test: Send "What's my debt for MST 123456?" → Returns debt data
- ✅ Manual test: Send "Track shipment ABC123" → Returns shipment status
- ✅ Manual test: Send "Analyze recent results" → Returns analysis or fallback message
- ✅ Load test: 10 concurrent users → All receive responses <3s

---

## 📋 Implementation Checklist

### Phase 1: Core Chat Flow (Week 1)
- [ ] Implement Chat API endpoint (`POST /v1/chat`)
- [ ] Create AgentRouter with keyword-based routing
- [ ] Implement AgentOrchestrator with LangGraph
- [ ] Test with single agent (AgentDebt) + 1 tool
- [ ] Verify message persistence

### Phase 2: Tool Integration (Week 1-2)
- [ ] Implement ToolLoader with DB + cache
- [ ] Create HTTPGetTool with auth support
- [ ] Add debt retrieval tools
- [ ] Add shipment tracking tool
- [ ] Test tool execution and error handling

### Phase 3: Multi-Agent Support (Week 2)
- [ ] Add AgentShipment configuration
- [ ] Add AgentOCR configuration
- [ ] Add AgentAnalysis configuration
- [ ] Implement agent routing logic
- [ ] Test agent switching

### Phase 4: Frontend Widget (Week 2-3)
- [ ] Create basic chat UI (React or Vanilla JS)
- [ ] Implement API client
- [ ] Add message rendering
- [ ] Test end-to-end flow
- [ ] Add error handling

### Phase 5: Polish & Testing (Week 3)
- [ ] Add logging and monitoring
- [ ] Performance testing
- [ ] Error scenario testing
- [ ] Documentation
- [ ] Demo preparation

---

## 🚫 Deferred Features

These will be implemented AFTER chatbot flow is proven:

1. **Admin Dashboard**
   - Agent CRUD UI
   - Tool management UI
   - Tenant settings

2. **Advanced Features**
   - Knowledge base upload
   - Analytics dashboard
   - Multi-tenant registration
   - User authentication

3. **Optimizations**
   - Response streaming
   - Batch tool execution
   - Advanced caching strategies

---

## 🔗 References

- LangChain ReAct Agent: https://python.langchain.com/docs/modules/agents/
- LangGraph: https://langchain-ai.github.io/langgraph/
- OpenRouter API: https://openrouter.ai/docs
- FastAPI WebSocket: https://fastapi.tiangolo.com/advanced/websockets/

---

**Plan Version**: 1.0
**Last Updated**: 2025-10-20
**Next Review**: After Phase 1 completion
