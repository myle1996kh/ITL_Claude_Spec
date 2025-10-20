# AgentHub - Multi-Tenant AI Agent Platform

A production-ready multi-tenant SaaS platform for deploying configurable AI agents via embeddable web widgets.

## Features

- **Multi-Tenant Architecture**: Complete tenant isolation with row-level security
- **Embeddable Chat Widget**: Easy-to-integrate JavaScript widget for any website
- **Real-time Communication**: WebSocket-based streaming responses
- **LangChain Integration**: Advanced agent orchestration with tool support
- **Configuration-Driven**: Database-backed agent configuration (no code deployment needed)
- **Tool System**: Extensible tool framework (HTTP, RAG, custom tools)
- **Conversation Persistence**: Chat history with Redis caching
- **API Key Authentication**: Secure tenant authentication

## Tech Stack

### Backend
- **Python 3.11+**
- **FastAPI**: Async web framework
- **SQLAlchemy 2.0**: Async ORM with PostgreSQL
- **LangChain 0.3+**: Agent orchestration
- **LangGraph**: State machine for agent workflows
- **Pydantic v2**: Data validation
- **Alembic**: Database migrations
- **Redis 7.x**: Caching layer
- **ChromaDB**: Vector database for RAG

### Frontend
- **TypeScript**: Widget implementation
- **Webpack**: Module bundler
- **Vanilla JS**: Lightweight embeddable widget

### Infrastructure
- **PostgreSQL 15+**: Primary database
- **Docker Compose**: Development environment

## Project Structure

```
Base_chatbot/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── chat.py          # WebSocket endpoint
│   │   │   │   ├── conversations.py # REST endpoints
│   │   │   │   ├── tenants.py       # Tenant info
│   │   │   │   └── router.py        # Route aggregation
│   │   │   └── deps.py              # Dependencies
│   │   ├── core/
│   │   │   ├── config.py            # Settings
│   │   │   ├── database.py          # Database connection
│   │   │   ├── cache.py             # Redis client
│   │   │   └── security.py          # Auth utilities
│   │   ├── models/
│   │   │   ├── base.py              # Base model
│   │   │   ├── tenant.py            # Tenant model
│   │   │   ├── user.py              # User model
│   │   │   ├── conversation.py      # Chat models
│   │   │   ├── agent.py             # Agent config
│   │   │   ├── llm.py               # LLM credentials
│   │   │   ├── tool.py              # Tool registry
│   │   │   └── knowledge.py         # Knowledge base
│   │   ├── schemas/
│   │   │   ├── conversation.py      # Pydantic schemas
│   │   │   └── agent.py             # Agent schemas
│   │   ├── services/
│   │   │   ├── llm_factory.py       # LLM provider factory
│   │   │   ├── tool_loader.py       # Dynamic tool loading
│   │   │   ├── agent_loader.py      # Agent config loader
│   │   │   ├── memory_service.py    # Conversation memory
│   │   │   └── orchestrator.py      # Agent orchestrator
│   │   ├── tools/
│   │   │   ├── base.py              # Base tool class
│   │   │   ├── http_get.py          # HTTP GET tool
│   │   │   └── rag.py               # RAG tool
│   │   └── main.py                  # FastAPI app
│   ├── alembic/
│   │   └── versions/                # Migrations
│   ├── scripts/
│   │   └── seed_db.py               # Database seeding
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── widget/
│       ├── src/
│       │   ├── index.ts             # Entry point
│       │   ├── widget.ts            # Widget UI
│       │   ├── websocket.ts         # WebSocket client
│       │   ├── storage.ts           # LocalStorage
│       │   └── styles.css           # Styles
│       ├── package.json
│       ├── tsconfig.json
│       └── webpack.config.js
├── docker-compose.yml
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Node.js 18 or higher
- Docker and Docker Compose
- Git

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Base_chatbot
```

### 2. Start Infrastructure Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL on port 5432
- Redis on port 6379

### 3. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env

# Edit .env and configure:
# - DATABASE_URL
# - REDIS_URL
# - SECRET_KEY
# - OPENAI_API_KEY (or other LLM provider)

# Run database migrations
alembic upgrade head

# Seed database with demo data
python scripts/seed_db.py
```

**Important**: After seeding, note the API key and Agent Config ID printed in the console.

### 4. Start Backend Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at `http://localhost:8000`
API docs at `http://localhost:8000/docs`

### 5. Frontend Widget Setup

```bash
cd frontend/widget

# Install dependencies
npm install

# Build widget
npm run build

# Output: dist/embed.js
```

### 6. Test the Widget

Create a test HTML file:

```html
<!DOCTYPE html>
<html>
<head>
    <title>AgentHub Widget Test</title>
</head>
<body>
    <h1>My Website</h1>

    <!-- AgentHub Widget -->
    <script
        src="http://localhost:8000/static/embed.js"
        data-api-url="http://localhost:8000"
        data-api-key="YOUR_API_KEY_HERE"
        data-agent-config-id="YOUR_AGENT_ID_HERE"
        data-position="bottom-right"
        data-primary-color="#007bff"
        data-title="Chat with AgentDebt">
    </script>
</body>
</html>
```

Replace `YOUR_API_KEY_HERE` and `YOUR_AGENT_ID_HERE` with values from the seed script output.

## Configuration

### Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Environment
ENV=development
DEBUG=True

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/agenthub

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-change-in-production

# CORS
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000

# LLM Provider (Example: OpenAI)
OPENAI_API_KEY=sk-...
```

### Database Schema

The platform uses 10 core tables:

1. **tenants**: Multi-tenant root
2. **users**: End users
3. **conversations**: Chat sessions
4. **messages**: Chat message history
5. **agent_configs**: Agent configurations
6. **tenant_llm_configs**: LLM API credentials
7. **tool_configs**: Tool registry
8. **tenant_tool_permissions**: Tool access control
9. **knowledge_documents**: RAG documents
10. **file_uploads**: File attachments

## API Usage

### Health Check

```bash
curl http://localhost:8000/health
```

### Get Tenant Info

```bash
curl http://localhost:8000/v1/tenants/me \
  -H "X-API-Key: YOUR_API_KEY"
```

### List Conversations

```bash
curl http://localhost:8000/v1/conversations \
  -H "X-API-Key: YOUR_API_KEY"
```

### WebSocket Chat

```javascript
const ws = new WebSocket(
  'ws://localhost:8000/v1/ws/chat?' +
  'api_key=YOUR_API_KEY&' +
  'agent_config_id=YOUR_AGENT_ID'
);

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'message',
    content: 'Hello!'
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data);
};
```

## Development

### Running Tests

```bash
cd backend
pytest
```

### Code Formatting

```bash
# Backend
black app/
isort app/
flake8 app/

# Frontend
cd frontend/widget
npm run lint
```

### Database Migrations

Create a new migration:

```bash
cd backend
alembic revision --autogenerate -m "description"
```

Apply migrations:

```bash
alembic upgrade head
```

### Adding Custom Tools

1. Create a new tool in `backend/app/tools/`:

```python
from app.tools.base import AgentHubBaseTool

class MyCustomTool(AgentHubBaseTool):
    name = "my_tool"
    description = "Tool description"

    async def _arun(self, query: str):
        # Implementation
        return result
```

2. Register in database:

```python
tool = ToolConfig(
    name="my_tool",
    tool_type="custom",
    config={...}
)
```

3. Grant permission to tenant:

```python
permission = TenantToolPermission(
    tenant_id=tenant_id,
    tool_id=tool.id,
    is_enabled=True
)
```

## Deployment

### Production Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Use strong `SECRET_KEY`
- [ ] Configure production database
- [ ] Set up Redis with persistence
- [ ] Configure CORS origins
- [ ] Enable HTTPS
- [ ] Set up monitoring
- [ ] Configure backups
- [ ] Review security headers
- [ ] Set up rate limiting

### Docker Production Build

```bash
docker build -t agenthub-backend ./backend
docker build -t agenthub-widget ./frontend/widget
```

## Architecture

### Multi-Tenant Isolation

- Row-level tenant_id filtering on all queries
- Tenant-namespaced Redis keys: `tenant:{id}:key`
- API key authentication per tenant
- Junction tables for shared resources

### Async-First Design

- Async SQLAlchemy 2.0 with asyncpg
- Async Redis client (aioredis)
- FastAPI async endpoints
- Non-blocking agent execution

### Agent Orchestration

- LangChain for tool integration
- LangGraph for state management
- Streaming responses via WebSocket
- Redis-cached agent configs (1h TTL)
- PostgreSQL message history

## Troubleshooting

### Database Connection Errors

- Verify PostgreSQL is running: `docker-compose ps`
- Check DATABASE_URL in `.env`
- Ensure migrations are applied: `alembic upgrade head`

### Redis Connection Errors

- Verify Redis is running: `docker-compose ps`
- Check REDIS_URL in `.env`
- Test connection: `redis-cli ping`

### Widget Not Loading

- Check browser console for errors
- Verify API URL is correct
- Ensure CORS is configured
- Check API key is valid

### WebSocket Disconnects

- Check network stability
- Verify firewall allows WebSocket
- Review backend logs for errors
- Check Redis connection

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Create an issue on GitHub
- Check the documentation at `/docs`
- Review the API reference

## Roadmap

### Phase 1: ✅ MVP (Current)
- [x] Multi-tenant infrastructure
- [x] Embeddable widget
- [x] WebSocket chat
- [x] Basic tools (HTTP, RAG)
- [x] Agent orchestration

### Phase 2: 🚧 Admin Dashboard (Next)
- [ ] React admin interface
- [ ] Agent configuration UI
- [ ] Tool management
- [ ] Analytics dashboard

### Phase 3: Knowledge Base
- [ ] Document upload
- [ ] Vector embeddings
- [ ] ChromaDB integration
- [ ] RAG search

### Phase 4: Advanced Features
- [ ] Multi-agent workflows
- [ ] Custom tool marketplace
- [ ] Webhooks
- [ ] Advanced analytics

## Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com/)
- [LangChain](https://langchain.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [PostgreSQL](https://www.postgresql.org/)
- [Redis](https://redis.io/)
