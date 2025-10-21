"""
Database seeding script for AgentHub

Creates:
- Demo Tenant with API key
- AgentDebt agent configuration
- Two tools (HTTP Get and RAG)
- Tenant tool permissions
- LLM configuration
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal, engine
from app.core.security import generate_api_key, encrypt_api_key
from app.models.base import Base
# Import all models to ensure they're registered with SQLAlchemy before any operations
from app.models import tenant, user, agent, llm, tool, conversation, knowledge  # noqa: F401
from app.models.tenant import Tenant
from app.models.agent import AgentConfig
from app.models.tool import ToolConfig, TenantToolPermission
from app.models.llm import TenantLLMConfig


async def create_tables():
    """Create all database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Database tables created")


async def seed_data():
    """Seed initial data"""
    async with AsyncSessionLocal() as db:
        # Check if data already exists
        result = await db.execute(select(Tenant))
        existing_tenant = result.scalar_one_or_none()

        if existing_tenant:
            print("⚠ Database already seeded. Skipping...")
            return

        # Create Demo Tenant
        api_key = generate_api_key()
        tenant = Tenant(
            name="Demo Tenant",
            domain="demo.example.com",
            api_key=api_key,
            is_active=True,
            settings={
                "max_conversations": 1000,
                "max_messages_per_conversation": 100,
            }
        )
        db.add(tenant)
        await db.flush()
        print(f"✓ Created tenant: {tenant.name}")
        print(f"  API Key: {api_key}")

        # Create LLM Configuration (OpenAI)
        # Note: User needs to set actual API key via admin
        llm_config = TenantLLMConfig(
            tenant_id=tenant.id,
            provider="openai",
            api_key=encrypt_api_key("YOUR_OPENAI_API_KEY_HERE"),
            base_url=None,
            default_model="gpt-4",
            priority=1,
            is_active=True,
        )
        db.add(llm_config)
        print("✓ Created LLM configuration (OpenAI)")
        print("  ⚠ Update API key in tenant_llm_configs table")

        # Create Tools
        http_tool = ToolConfig(
            name="web_search",
            description="Search the web or fetch content from URLs",
            tool_type="http_get",
            config={
                "allowed_domains": [
                    "wikipedia.org",
                    "api.github.com",
                    "jsonplaceholder.typicode.com"
                ],
                "timeout": 10,
                "max_response_size": 1048576,  # 1MB
            },
            input_schema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to fetch"
                    }
                },
                "required": ["url"]
            }
        )
        db.add(http_tool)
        await db.flush()
        print(f"✓ Created tool: {http_tool.name}")

        rag_tool = ToolConfig(
            name="knowledge_search",
            description="Search the knowledge base for information",
            tool_type="rag",
            config={
                "collection_name": f"tenant_{tenant.id}",
                "top_k": 5,
            },
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results",
                        "default": 5
                    }
                },
                "required": ["query"]
            }
        )
        db.add(rag_tool)
        await db.flush()
        print(f"✓ Created tool: {rag_tool.name}")

        # Create Tenant Tool Permissions
        http_permission = TenantToolPermission(
            tenant_id=tenant.id,
            tool_id=http_tool.id,
            is_enabled=True,
            rate_limit=60,  # 60 requests per minute
        )
        db.add(http_permission)

        rag_permission = TenantToolPermission(
            tenant_id=tenant.id,
            tool_id=rag_tool.id,
            is_enabled=True,
            rate_limit=120,  # 120 requests per minute
        )
        db.add(rag_permission)
        print("✓ Created tool permissions")

        # Create AgentDebt Agent Configuration
        agent_config = AgentConfig(
            tenant_id=tenant.id,
            name="AgentDebt",
            llm_provider="openai",
            llm_model="gpt-4",
            system_prompt="""You are AgentDebt, a helpful AI assistant specialized in providing information and assistance.

Your capabilities:
- Answer questions accurately and concisely
- Search the web for current information when needed
- Search the knowledge base for specific documentation
- Provide helpful suggestions and guidance

Guidelines:
- Be friendly, professional, and helpful
- If you don't know something, admit it
- Use tools when appropriate to provide accurate information
- Keep responses clear and well-structured
- Ask clarifying questions when needed""",
            temperature=0.7,
            max_tokens=2000,
            memory_config={
                "type": "buffer",
                "max_messages": 20,
            },
            tool_ids=[str(http_tool.id), str(rag_tool.id)]
        )
        db.add(agent_config)
        await db.flush()
        print(f"✓ Created agent: {agent_config.name}")
        print(f"  Agent ID: {agent_config.id}")

        # Commit all changes
        await db.commit()
        print("\n✅ Database seeded successfully!")
        print("\nNext steps:")
        print(f"1. Update OpenAI API key in database for tenant {tenant.id}")
        print(f"2. Use API Key: {api_key}")
        print(f"3. Use Agent Config ID: {agent_config.id}")
        print("4. Start the backend server: uvicorn app.main:app --reload")
        print("5. Test with the widget or API calls")


async def main():
    """Main execution function"""
    print("AgentHub Database Seeding")
    print("=" * 50)
    print()

    try:
        await create_tables()
        await seed_data()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
