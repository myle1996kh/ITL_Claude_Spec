# PostgreSQL Setup Guide for AgentHub

## Option 1: Install PostgreSQL on Windows (Recommended)

### Step 1: Download PostgreSQL
1. Visit: https://www.postgresql.org/download/windows/
2. Download **PostgreSQL 15 or 16** installer from EDB
3. Or direct link: https://www.enterprisedb.com/downloads/postgres-postgresql-downloads

### Step 2: Install PostgreSQL
1. Run the installer
2. **Important settings during installation:**
   - Port: `5432` (default)
   - Password for `postgres` superuser: `123456` (or your choice)
   - Leave other settings as default
3. Complete the installation

### Step 3: Add PostgreSQL to PATH (Optional but helpful)
1. Open System Environment Variables
2. Edit PATH variable
3. Add: `C:\Program Files\PostgreSQL\15\bin` (or your version)

### Step 4: Create Database
Open Command Prompt or PowerShell and run:

```powershell
# Connect to PostgreSQL (enter password: 123456)
psql -U postgres

# Then run these commands in psql:
CREATE USER agenthub WITH PASSWORD '123456';
CREATE DATABASE agenthub OWNER agenthub;
GRANT ALL PRIVILEGES ON DATABASE agenthub TO agenthub;
\c agenthub
GRANT ALL ON SCHEMA public TO agenthub;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
\q
```

**Or use the provided SQL script:**
```powershell
psql -U postgres -f backend/setup_database.sql
```

---

## Option 2: Use Docker (Alternative)

If you have Docker installed:

```powershell
# Start PostgreSQL in Docker
docker run --name agenthub-postgres `
  -e POSTGRES_USER=agenthub `
  -e POSTGRES_PASSWORD=123456 `
  -e POSTGRES_DB=agenthub `
  -p 5432:5432 `
  -d postgres:15
```

---

## Verify Database Connection

After setup, test the connection:

```powershell
cd backend
.venv\Scripts\python.exe -c "from app.core.database import engine; import asyncio; asyncio.run(engine.connect())"
```

If successful, you'll see no errors!

---

## Next Steps

After PostgreSQL is set up:

1. **Run Alembic migrations** (creates all tables):
   ```powershell
   cd backend
   .venv\Scripts\alembic.exe upgrade head
   ```

2. **Seed demo data** (optional):
   ```powershell
   .venv\Scripts\python.exe scripts/seed_db.py
   ```

3. **Start the backend**:
   ```powershell
   .venv\Scripts\uvicorn.exe app.main:app --reload
   ```

---

## Troubleshooting

### Connection refused
- Ensure PostgreSQL service is running:
  - Windows: Check Services (services.msc) for "postgresql-x64-15"
  - Or: `net start postgresql-x64-15`

### Authentication failed
- Verify password in `backend/.env` matches what you set
- Default is `123456` in this setup

### Port already in use
- Check if another service is using port 5432
- Change port in PostgreSQL config and update DATABASE_URL
