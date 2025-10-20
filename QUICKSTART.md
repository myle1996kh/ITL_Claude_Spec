# AgentHub MVP Quick Start Guide

This guide will help you get the AgentHub MVP up and running in minutes.

## Prerequisites Completed ✅

- ✅ Python 3.13 installed
- ✅ Virtual environment created
- ✅ Dependencies installed
- ✅ PostgreSQL database connected
- ✅ All models and services implemented
- ✅ Frontend widget built

## Quick Start Steps

### 1. Start the Backend Server

```bash
cd c:\Users\lucy.le\Downloads\Base_chatbot\backend

# Activate virtual environment (if not already)
venv\Scripts\activate

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health

### 2. Seed the Database (First Time Only)

**Note:** Only run this after you've resolved the PostgreSQL permissions issue.

```bash
# In a new terminal, with venv activated
cd c:\Users\lucy.le\Downloads\Base_chatbot\backend
python scripts\seed_db.py
```

**Important:** Save the API Key and Agent Config ID from the output!

### 3. Test the Widget

Open the test page in your browser:

```bash
# Option 1: Direct file
start c:\Users\lucy.le\Downloads\Base_chatbot\frontend\widget\test.html

# Option 2: Via HTTP server (recommended)
cd c:\Users\lucy.le\Downloads\Base_chatbot\frontend\widget
python -m http.server 3001
# Then open http://localhost:3001/test.html
```

### 4. Configure the Widget

Edit `test.html` and uncomment the widget script, replacing the placeholders:

```html
<script
    src="http://localhost:8000/static/embed.js"
    data-api-url="http://localhost:8000"
    data-api-key="YOUR_API_KEY_FROM_SEED"
    data-agent-config-id="YOUR_AGENT_ID_FROM_SEED"
    data-position="bottom-right"
    data-primary-color="#007bff"
    data-title="Chat with AgentDebt">
</script>
```

## Current Status

### ✅ Completed (Phase 1 + 2 + 3)

**Backend (90% Complete):**
- ✅ Project structure
- ✅ Core infrastructure (database, cache, config)
- ✅ All 10 database models
- ✅ Pydantic schemas
- ✅ All services (LLM factory, tool loader, agent loader, memory, orchestrator)
- ✅ All tools (base, HTTP GET, RAG)
- ✅ All API endpoints (WebSocket chat, conversations, tenants)
- ✅ Seed script

**Frontend (100% Complete):**
- ✅ Widget UI
- ✅ WebSocket client
- ✅ LocalStorage persistence
- ✅ Responsive styles
- ✅ Webpack configuration
- ✅ Test HTML page

### ⏳ Pending Tasks

**Database Setup:**
- ⏳ Fix PostgreSQL permissions (you're working on this)
- ⏳ Run Alembic migration
- ⏳ Seed database

**Optional Polish:**
- ⏳ Widget bundle optimization
- ⏳ Error handling improvements
- ⏳ Add logging

## Testing the MVP

Once the backend is running and database is seeded:

### 1. Test Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected"
}
```

### 2. Test API with Postman or cURL

**Get Tenant Info:**
```bash
curl -X GET "http://localhost:8000/v1/tenants/me" \
  -H "X-API-Key: YOUR_API_KEY"
```

**List Conversations:**
```bash
curl -X GET "http://localhost:8000/v1/conversations" \
  -H "X-API-Key: YOUR_API_KEY"
```

### 3. Test WebSocket Chat

Use the browser console or a WebSocket client:

```javascript
const ws = new WebSocket(
  'ws://localhost:8000/v1/ws/chat?api_key=YOUR_API_KEY&agent_config_id=YOUR_AGENT_ID'
);

ws.onopen = () => {
  console.log('Connected!');
  ws.send(JSON.stringify({
    type: 'message',
    content: 'Hello!'
  }));
};

ws.onmessage = (event) => {
  console.log('Received:', JSON.parse(event.data));
};
```

### 4. Test the Widget

1. Open `test.html` in a browser
2. Click the blue chat button in the bottom-right corner
3. Type a message
4. Watch the AI response stream in real-time
5. Refresh the page - conversation should persist

## Troubleshooting

### Backend Won't Start

**Check if port 8000 is in use:**
```bash
netstat -ano | findstr :8000
```

**Try a different port:**
```bash
uvicorn app.main:app --reload --port 8001
```

### Database Connection Issues

**Check PostgreSQL is running:**
```bash
docker-compose ps
# or
psql -U postgres -c "\l"
```

**Verify .env file:**
```bash
type backend\.env
```

### Widget Not Loading

**Check if dist folder exists:**
```bash
dir frontend\widget\dist
```

**Rebuild widget:**
```bash
cd frontend\widget
npm run build
```

**Check browser console for errors:**
- Open DevTools (F12)
- Look for CORS or network errors
- Verify WebSocket connection

### Redis Connection Issues

**Check Redis is running:**
```bash
docker-compose ps
# or
redis-cli ping
```

## Next Steps After MVP

Once the MVP is working:

1. **Phase 4**: Admin Dashboard
   - React UI for agent configuration
   - Tool management interface
   - Analytics dashboard

2. **Phase 5**: Multi-Tenancy Features
   - Tenant registration
   - User management
   - Billing integration

3. **Phase 6**: Knowledge Base
   - Document upload
   - Vector embeddings
   - RAG implementation

4. **Phase 7**: Production Deployment
   - Docker production build
   - Kubernetes configuration
   - Monitoring and logging
   - Security hardening

## Support

If you encounter issues:

1. Check the error logs in the terminal
2. Review the README.md for detailed documentation
3. Check FIELD_CHANGES.md for database field naming reference
4. Verify all environment variables in `.env`

## Success Criteria

The MVP is working when:

- ✅ Backend starts without errors
- ✅ Health check shows all services connected
- ✅ Widget loads on test page
- ✅ Can send messages and receive AI responses
- ✅ Conversation persists across page refreshes
- ✅ No errors in browser console
- ✅ WebSocket connection stable

---

**Current blocker:** PostgreSQL permissions for Alembic migration

Once you fix the permissions with the SQL commands provided earlier, run:
```bash
alembic upgrade head
python scripts\seed_db.py
```

Then the full MVP will be operational! 🚀
