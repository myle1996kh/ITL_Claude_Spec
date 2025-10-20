"""Tool loader for dynamically loading tools based on tenant permissions"""

from typing import List, Optional
from uuid import UUID

from langchain.tools import BaseTool
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tool import ToolConfig, TenantToolPermission
from app.core.cache import get_cached, set_cached


class ToolLoader:
    """Loads and manages tools for agents based on tenant permissions"""

    def __init__(self, db: AsyncSession, tenant_id: UUID):
        """
        Initialize tool loader.

        Args:
            db: Database session
            tenant_id: Tenant ID for permission checking
        """
        self.db = db
        self.tenant_id = tenant_id
        self._tool_registry = {}

    async def load_tools(self, tool_ids: List[UUID]) -> List[BaseTool]:
        """
        Load tools by IDs with permission checking.

        Args:
            tool_ids: List of tool configuration IDs

        Returns:
            List of instantiated LangChain BaseTool objects

        Raises:
            ValueError: If tool not found or permission denied
        """
        if not tool_ids:
            return []

        tools = []
        for tool_id in tool_ids:
            tool = await self._load_single_tool(tool_id)
            if tool:
                tools.append(tool)

        return tools

    async def _load_single_tool(self, tool_id: UUID) -> Optional[BaseTool]:
        """
        Load a single tool with permission checking and caching.

        Args:
            tool_id: Tool configuration ID

        Returns:
            Instantiated tool or None if not permitted

        Raises:
            ValueError: If tool not found
        """
        # Check cache first
        cache_key = f"tool:{tool_id}"
        cached_tool = await get_cached(str(self.tenant_id), cache_key)
        if cached_tool:
            return self._instantiate_tool(cached_tool)

        # Load tool configuration
        result = await self.db.execute(
            select(ToolConfig).where(ToolConfig.id == tool_id)
        )
        tool_config = result.scalar_one_or_none()

        if not tool_config:
            raise ValueError(f"Tool configuration not found: {tool_id}")

        # Check tenant permission
        permission_result = await self.db.execute(
            select(TenantToolPermission)
            .where(
                and_(
                    TenantToolPermission.tenant_id == self.tenant_id,
                    TenantToolPermission.tool_id == tool_id,
                    TenantToolPermission.is_enabled == True,
                )
            )
        )
        permission = permission_result.scalar_one_or_none()

        if not permission:
            # Tool not permitted for this tenant
            return None

        # Cache tool config
        tool_data = {
            "id": str(tool_config.id),
            "name": tool_config.name,
            "description": tool_config.description,
            "tool_type": tool_config.tool_type,
            "config": tool_config.config,
            "rate_limit": permission.rate_limit,
        }
        await set_cached(str(self.tenant_id), cache_key, tool_data, ttl=3600)

        return self._instantiate_tool(tool_data)

    def _instantiate_tool(self, tool_data: dict) -> Optional[BaseTool]:
        """
        Instantiate a tool from configuration data.

        Args:
            tool_data: Tool configuration dictionary

        Returns:
            Instantiated BaseTool or None
        """
        tool_type = tool_data.get("tool_type")

        # Import tool classes dynamically
        if tool_type == "http_get":
            from app.tools.http_get import HTTPGetTool
            return HTTPGetTool(
                name=tool_data["name"],
                description=tool_data["description"],
                config=tool_data["config"],
            )

        elif tool_type == "rag":
            from app.tools.rag import RAGTool
            return RAGTool(
                name=tool_data["name"],
                description=tool_data["description"],
                config=tool_data["config"],
                tenant_id=self.tenant_id,
            )

        # Add more tool types here as they are implemented
        else:
            return None

    async def get_available_tools(self) -> List[dict]:
        """
        Get list of all tools available to the tenant.

        Returns:
            List of tool configuration dictionaries
        """
        result = await self.db.execute(
            select(ToolConfig, TenantToolPermission)
            .join(
                TenantToolPermission,
                and_(
                    TenantToolPermission.tool_id == ToolConfig.id,
                    TenantToolPermission.tenant_id == self.tenant_id,
                    TenantToolPermission.is_enabled == True,
                ),
            )
        )
        rows = result.all()

        tools = []
        for tool_config, permission in rows:
            tools.append({
                "id": str(tool_config.id),
                "name": tool_config.name,
                "description": tool_config.description,
                "tool_type": tool_config.tool_type,
                "rate_limit": permission.rate_limit,
            })

        return tools

    def register_tool_class(self, tool_type: str, tool_class):
        """
        Register a custom tool class for dynamic loading.

        Args:
            tool_type: Tool type identifier
            tool_class: Tool class (must inherit from BaseTool)
        """
        self._tool_registry[tool_type] = tool_class
