# Field Name Changes - SQLAlchemy Reserved Name Fix

## Issue
SQLAlchemy reserves the name `metadata` in the Declarative API. All columns named `metadata` needed to be renamed.

## Changes Made

### 1. User Model (`app/models/user.py`)
- **Before:** `metadata`
- **After:** `user_metadata`

### 2. Conversation Model (`app/models/conversation.py`)
- **Before:** `metadata`
- **After:** `conversation_metadata`
- **Also fixed:** Added `tenant_id` field
- **Also fixed:** Renamed `agent_id` to `agent_config_id`

### 3. Message Model (`app/models/conversation.py`)
- **Before:** `metadata`
- **After:** `message_metadata`

### 4. KnowledgeDocument Model (`app/models/knowledge.py`)
- **Before:** `metadata`
- **After:** `document_metadata`

### 5. FileUpload Model (`app/models/knowledge.py`)
- **Before:** `metadata`
- **After:** `file_metadata`

## Schema Updates

Updated corresponding Pydantic schemas in `app/schemas/conversation.py`:
- `ConversationCreate.conversation_metadata`
- `ConversationResponse.conversation_metadata`

## API Updates

Updated `app/api/v1/chat.py`:
- Conversation creation now uses `conversation_metadata={}`

## Migration Instructions

1. Generate migration:
   ```bash
   alembic revision --autogenerate -m "Initial schema"
   ```

2. Apply migration:
   ```bash
   alembic upgrade head
   ```

3. Seed database:
   ```bash
   python scripts/seed_db.py
   ```

## Important Notes

- All JSON/JSONB columns that were named `metadata` have been prefixed with their entity type
- This maintains clarity about which metadata belongs to which entity
- The naming convention is: `{entity}_metadata` (e.g., `user_metadata`, `conversation_metadata`)
