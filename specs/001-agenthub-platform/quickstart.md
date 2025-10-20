# Quickstart Guide: AgentHub Development Setup

**Feature**: AgentHub Multi-Tenant AI Agent Platform
**Date**: 2025-10-20
**Target Audience**: Developers setting up local development environment

## Prerequisites

Before starting, ensure you have:

- **Python**: 3.11+ ([Download](https://www.python.org/downloads/))
- **Docker**: 20.10+ with Docker Compose ([Download](https://docs.docker.com/get-docker/))
- **Git**: 2.30+ ([Download](https://git-scm.com/downloads))
- **Node.js**: 18+ (for frontend development) ([Download](https://nodejs.org/))
- **PostgreSQL Client**: `psql` CLI tool (optional, for database inspection)

**Minimum System Requirements**:
- 8GB RAM
- 10GB free disk space
- Internet connection (for pulling Docker images, Python packages, LLM API calls)

---

## Setup Overview

**Estimated Time**: 15-20 minutes

**Steps**:
1. Clone repository and setup environment
2. Start database and cache services (Docker Compose)
3. Run database migrations (Alembic)
4. Seed demo data (AgentDebt agent + tools)
5. Start backend API server
6. Verify setup with API health check
7. (Optional) Start frontend dashboard

---

## Step 1: Clone Repository & Environment Setup

```bash
# Clone repository
git clone https://github.com/your-org/agenthub.git
cd agenthub

# Create Python virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install backend dependencies
cd backend
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development tools (pytest, black, etc.)

# Copy environment template
cp .env.example .env
```

**Edit `.env` file** with your configuration:

```bash
# Database Configuration
DATABASE_URL=postgresql+asyncpg://agenthub:dev_password@localhost:5432/agenthub

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# LLM Provider API Keys (for testing AgentDebt)
OPENAI_API_KEY=sk-proj-your-openai-key-here
GEMINI_API_KEY=your-gemini-key-here  # Optional

# Application Settings
ENV=development
DEBUG=true
LOG_LEVEL=INFO

# Security (auto-generated for development)
SECRET_KEY=dev_secret_key_change_in_production
```

---

## Step 2: Start Database & Cache Services

```bash
# From repository root
docker-compose up -d postgres redis

# Verify services are running
docker-compose ps

# Expected output:
# NAME                COMMAND                  STATUS              PORTS
# agenthub-postgres   "docker-entrypoint.s…"   Up 10 seconds       0.0.0.0:5432->5432/tcp
# agenthub-redis      "docker-entrypoint.s…"   Up 10 seconds       0.0.0.0:6379->6379/tcp
```

**Test Database Connection**:
```bash
psql -h localhost -U agenthub -d agenthub
# Password: dev_password
# Should connect successfully and show: agenthub=#
# Type \q to exit
```

**Test Redis Connection**:
```bash
redis-cli ping
# Expected output: PONG
```

---

## Step 3: Run Database Migrations

```bash
cd backend

# Initialize Alembic (if not already initialized)
alembic upgrade head

# Expected output:
# INFO  [alembic.runtime.migration] Running upgrade  -> 001_init_base_schema, init base schema
# INFO  [alembic.runtime.migration] All upgrades applied
```

**Verify Tables Created**:
```bash
psql -h localhost -U agenthub -d agenthub -c "\dt"

# Expected output (10 tables):
#  Schema |           Name             | Type  |  Owner
# --------+----------------------------+-------+----------
#  public | tenants                    | table | agenthub
#  public | users                      | table | agenthub
#  public | conversations              | table | agenthub
#  public | messages                   | table | agenthub
#  public | agent_configs              | table | agenthub
#  public | tenant_llm_configs         | table | agenthub
#  public | tool_configs               | table | agenthub
#  public | tenant_tool_permissions    | table | agenthub
#  public | knowledge_documents        | table | agenthub
#  public | file_uploads               | table | agenthub
```

---

## Step 4: Seed Demo Data

```bash
# From backend/ directory
python scripts/seed_db.py

# Expected output:
# [INFO] Creating Demo Tenant...
# [INFO] ✓ Tenant created: Demo Company (ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890)
# [INFO] Creating Demo LLM Config (OpenAI)...
# [INFO] ✓ LLM config created for OpenAI
# [INFO] Creating Tools...
# [INFO] ✓ Tool created: get_debt_by_mst
# [INFO] ✓ Tool created: get_debt_by_salesman
# [INFO] ✓ Tool created: search_knowledge
# [INFO] Creating Tenant Tool Permissions...
# [INFO] ✓ Permissions granted for 3 tools
# [INFO] Creating AgentDebt Agent...
# [INFO] ✓ Agent created: AgentDebt (ID: d4e5f6a7-b8c9-0123-def1-234567890123)
# [INFO] ========================================
# [INFO] Seed complete! Demo API Key: demo_key_12345
# [INFO] ========================================
```

**Save the API Key**: `demo_key_12345` (you'll need this for testing)

---

## Step 5: Start Backend API Server

```bash
# From backend/ directory
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Expected output:
# INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
# INFO:     Started reloader process [12345] using StatReload
# INFO:     Started server process [12346]
# INFO:     Waiting for application startup.
# INFO:     Application startup complete.
```

**Server is now running at**: `http://localhost:8000`

---

## Step 6: Verify Setup (API Health Check)

**Open new terminal** and run:

```bash
# Health check
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","database":"connected","redis":"connected"}

# Get demo tenant info
curl -H "X-API-Key: demo_key_12345" http://localhost:8000/v1/tenants/me

# Expected response:
# {
#   "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
#   "name": "Demo Company",
#   "domain": "demo.agenthub.example",
#   "is_active": true,
#   "settings": {"max_agents": 5, "max_conversations_per_day": 1000},
#   "created_at": "2025-01-20T10:00:00Z"
# }

# List agents
curl -H "X-API-Key: demo_key_12345" http://localhost:8000/v1/agents

# Expected response:
# {
#   "agents": [
#     {
#       "id": "d4e5f6a7-b8c9-0123-def1-234567890123",
#       "name": "AgentDebt",
#       "description": "Handles customer debt lookups by MST or salesperson",
#       "llm_provider": "openai",
#       "llm_model": "gpt-4o-mini",
#       "is_active": true
#     }
#   ],
#   "total": 1
# }
```

**✅ Backend setup complete!**

---

## Step 7 (Optional): Start Frontend Dashboard

**In new terminal**:

```bash
cd frontend/admin

# Install dependencies
npm install

# Start development server
npm run dev

# Expected output:
#   VITE v5.x.x  ready in 500 ms
#
#   ➜  Local:   http://localhost:5173/
#   ➜  Network: http://192.168.1.100:5173/
```

**Open dashboard**: `http://localhost:5173`

**Login with Demo API Key**: `demo_key_12345`

---

## Testing the Agent (WebSocket Chat)

### Option 1: Using `wscat` (WebSocket CLI)

```bash
# Install wscat globally
npm install -g wscat

# Connect to chat WebSocket
# First create a conversation (returns conversation_id)
curl -X POST -H "X-API-Key: demo_key_12345" \
  -H "Content-Type: application/json" \
  -d '{"agent_id":"d4e5f6a7-b8c9-0123-def1-234567890123", "user_id":"<create_user_id>"}' \
  http://localhost:8000/v1/conversations

# Use returned conversation_id in WebSocket connection
wscat -c "ws://localhost:8000/ws/chat/{conversation_id}" \
  -H "X-API-Key: demo_key_12345"

# Send message (paste this JSON and press Enter)
{"type":"message","content":"What is the debt for MST 0123456789?"}

# You should see streaming tokens and final response
```

### Option 2: Using Frontend Widget (Embedded Test Page)

```bash
cd frontend/widget

# Install dependencies
npm install

# Build widget
npm run build

# Serve test page
npx http-server . -p 8080

# Open http://localhost:8080/test.html in browser
```

The test page includes the 2-line embed code:

```html
<div id="agenthub-widget"></div>
<script src="http://localhost:8000/widget/embed.js" data-api-key="demo_key_12345"></script>
```

You should see the chat widget in the bottom-right corner. Try asking:
- "What is the debt for MST 0123456789?"
- "Show me debts for salesperson John Doe"

---

## Common Issues & Troubleshooting

### Issue: Database connection refused

**Symptom**:
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution**:
```bash
# Verify PostgreSQL container is running
docker-compose ps postgres

# Restart if needed
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

---

### Issue: Redis connection refused

**Symptom**:
```
redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379
```

**Solution**:
```bash
# Verify Redis container is running
docker-compose ps redis

# Restart if needed
docker-compose restart redis

# Test connection
redis-cli ping  # Should return PONG
```

---

### Issue: Alembic migration fails

**Symptom**:
```
ERROR [alembic.runtime.migration] Can't locate revision identified by '001_init_base_schema'
```

**Solution**:
```bash
# Reset Alembic (WARNING: Deletes all data!)
alembic downgrade base
alembic upgrade head

# Or manually drop database and recreate
dropdb -h localhost -U agenthub agenthub
createdb -h localhost -U agenthub agenthub
alembic upgrade head
python scripts/seed_db.py
```

---

### Issue: OpenAI API key invalid

**Symptom**:
```
openai.error.AuthenticationError: Invalid API key
```

**Solution**:
1. Verify `.env` file has correct `OPENAI_API_KEY`
2. Restart backend server (uvicorn) to reload environment variables
3. Test API key directly:
```bash
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

---

### Issue: Port 8000 already in use

**Symptom**:
```
ERROR:    [Errno 48] Address already in use
```

**Solution**:
```bash
# Find process using port 8000
lsof -i :8000  # On macOS/Linux
netstat -ano | findstr :8000  # On Windows

# Kill process or use different port
uvicorn app.main:app --reload --port 8001
```

---

## Next Steps

### Development Workflow

1. **Make Code Changes**: Edit files in `backend/app/` or `frontend/`
2. **Auto-Reload**: Uvicorn (backend) and Vite (frontend) auto-reload on file changes
3. **Run Tests**:
```bash
# Backend unit tests
pytest tests/unit

# Backend integration tests (requires running database)
pytest tests/integration

# Frontend tests
cd frontend/admin && npm test
```

4. **Database Changes**:
```bash
# Create new migration after model changes
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head
```

5. **Linting & Formatting**:
```bash
# Backend (Python)
black app/
isort app/
flake8 app/

# Frontend (TypeScript)
cd frontend/admin && npm run lint
```

### Explore Features

- **Admin Dashboard**: `http://localhost:5173` (create agents, upload knowledge)
- **API Documentation**: `http://localhost:8000/docs` (Swagger UI)
- **Database Inspection**: `psql -h localhost -U agenthub -d agenthub`
- **Redis Monitoring**: `redis-cli monitor` (watch real-time commands)

### Resources

- **Specification**: [spec.md](spec.md) - Feature requirements
- **Data Model**: [data-model.md](data-model.md) - Database schema
- **API Contracts**: [contracts/README.md](contracts/README.md) - REST & WebSocket APIs
- **Implementation Plan**: [plan.md](plan.md) - Technical architecture

---

## Environment Variables Reference

### Backend (.env)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | - | PostgreSQL connection string |
| `REDIS_URL` | Yes | - | Redis connection string |
| `OPENAI_API_KEY` | Conditional | - | Required if using OpenAI models |
| `GEMINI_API_KEY` | Conditional | - | Required if using Gemini models |
| `ENV` | No | `development` | Environment (development/production) |
| `DEBUG` | No | `false` | Enable debug logging |
| `LOG_LEVEL` | No | `INFO` | Logging level (DEBUG/INFO/WARNING/ERROR) |
| `SECRET_KEY` | Yes | - | Application secret key (generate with `openssl rand -hex 32`) |

---

## Docker Compose Services

| Service | Port | Purpose |
|---------|------|---------|
| `postgres` | 5432 | PostgreSQL 15 database |
| `redis` | 6379 | Redis 7.x cache |
| `backend` | 8000 | FastAPI application server |
| `frontend` | 3000 | React admin dashboard (production only) |

**Useful Commands**:
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop all services
docker-compose down

# Reset database (WARNING: Deletes all data)
docker-compose down -v
docker-compose up -d postgres redis
```

---

## Summary

✅ **Congratulations!** You've successfully set up AgentHub locally.

**What You Have**:
- ✅ PostgreSQL database with 10 tables migrated
- ✅ Redis cache running
- ✅ Demo tenant with API key: `demo_key_12345`
- ✅ AgentDebt agent configured with 3 tools
- ✅ Backend API running at `http://localhost:8000`
- ✅ (Optional) Frontend dashboard at `http://localhost:5173`

**Next Milestones**:
1. **Phase 2**: Agent Orchestrator + Tool Loader implementation
2. **Phase 3**: Widget + Admin Dashboard completion
3. **Phase 4**: RAG Integration (ChromaDB)
4. **Phase 5**: Analytics & Monitoring

Happy coding! 🚀
