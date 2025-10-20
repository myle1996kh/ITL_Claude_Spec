"""Agent loader for loading and caching agent configurations"""

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import AgentConfig
from app.core.cache import get_cached, set_cached


class AgentLoader:
    """Loads and caches agent configurations"""

    def __init__(self, db: AsyncSession, tenant_id: UUID):
        """
        Initialize agent loader.

        Args:
            db: Database session
            tenant_id: Tenant ID for filtering
        """
        self.db = db
        self.tenant_id = tenant_id

    async def load_agent_config(self, agent_config_id: UUID) -> AgentConfig:
        """
        Load agent configuration by ID with caching.

        Args:
            agent_config_id: Agent configuration ID

        Returns:
            AgentConfig instance

        Raises:
            ValueError: If agent not found or belongs to different tenant
        """
        # Check cache first
        cache_key = f"agent_config:{agent_config_id}"
        cached_config = await get_cached(str(self.tenant_id), cache_key)

        if cached_config:
            # Reconstruct AgentConfig from cached data
            return self._dict_to_agent_config(cached_config)

        # Load from database
        result = await self.db.execute(
            select(AgentConfig)
            .where(AgentConfig.id == agent_config_id)
            .where(AgentConfig.tenant_id == self.tenant_id)
        )
        agent_config = result.scalar_one_or_none()

        if not agent_config:
            raise ValueError(
                f"Agent configuration not found or access denied: {agent_config_id}"
            )

        # Cache for 1 hour (3600 seconds)
        config_data = self._agent_config_to_dict(agent_config)
        await set_cached(str(self.tenant_id), cache_key, config_data, ttl=3600)

        return agent_config

    async def get_default_agent(self) -> Optional[AgentConfig]:
        """
        Get the default agent for the tenant.

        Returns:
            AgentConfig instance or None if no agents configured
        """
        # Try cache first
        cache_key = "default_agent"
        cached_config = await get_cached(str(self.tenant_id), cache_key)

        if cached_config:
            return self._dict_to_agent_config(cached_config)

        # Load from database - get first agent (could add is_default flag later)
        result = await self.db.execute(
            select(AgentConfig)
            .where(AgentConfig.tenant_id == self.tenant_id)
            .order_by(AgentConfig.created_at.asc())
            .limit(1)
        )
        agent_config = result.scalar_one_or_none()

        if agent_config:
            config_data = self._agent_config_to_dict(agent_config)
            await set_cached(str(self.tenant_id), cache_key, config_data, ttl=3600)

        return agent_config

    async def invalidate_cache(self, agent_config_id: UUID):
        """
        Invalidate cached agent configuration.

        Args:
            agent_config_id: Agent configuration ID
        """
        from app.core.cache import delete_cached

        cache_key = f"agent_config:{agent_config_id}"
        await delete_cached(str(self.tenant_id), cache_key)

        # Also invalidate default agent cache
        await delete_cached(str(self.tenant_id), "default_agent")

    def _agent_config_to_dict(self, agent_config: AgentConfig) -> dict:
        """
        Convert AgentConfig to dictionary for caching.

        Args:
            agent_config: AgentConfig instance

        Returns:
            Dictionary representation
        """
        return {
            "id": str(agent_config.id),
            "tenant_id": str(agent_config.tenant_id),
            "name": agent_config.name,
            "llm_provider": agent_config.llm_provider,
            "llm_model": agent_config.llm_model,
            "system_prompt": agent_config.system_prompt,
            "temperature": agent_config.temperature,
            "max_tokens": agent_config.max_tokens,
            "memory_config": agent_config.memory_config,
            "tool_ids": [str(tool_id) for tool_id in agent_config.tool_ids],
            "created_at": agent_config.created_at.isoformat(),
            "updated_at": agent_config.updated_at.isoformat(),
        }

    def _dict_to_agent_config(self, data: dict) -> AgentConfig:
        """
        Reconstruct AgentConfig from cached dictionary.

        Args:
            data: Dictionary representation

        Returns:
            AgentConfig instance
        """
        from datetime import datetime

        agent_config = AgentConfig()
        agent_config.id = UUID(data["id"])
        agent_config.tenant_id = UUID(data["tenant_id"])
        agent_config.name = data["name"]
        agent_config.llm_provider = data["llm_provider"]
        agent_config.llm_model = data["llm_model"]
        agent_config.system_prompt = data["system_prompt"]
        agent_config.temperature = data["temperature"]
        agent_config.max_tokens = data["max_tokens"]
        agent_config.memory_config = data["memory_config"]
        agent_config.tool_ids = [UUID(tool_id) for tool_id in data["tool_ids"]]
        agent_config.created_at = datetime.fromisoformat(data["created_at"])
        agent_config.updated_at = datetime.fromisoformat(data["updated_at"])

        return agent_config
