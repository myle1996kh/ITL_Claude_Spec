"""Base tool interface for AgentHub tools"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Type

from langchain.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun, AsyncCallbackManagerForToolRun
from pydantic import BaseModel, Field


class AgentHubToolInput(BaseModel):
    """Base input schema for AgentHub tools"""
    pass


class AgentHubBaseTool(BaseTool, ABC):
    """
    Base class for all AgentHub tools.

    Inherits from LangChain's BaseTool and adds AgentHub-specific functionality
    like rate limiting, tenant isolation, and configuration management.
    """

    # Tool configuration from database
    config: Dict[str, Any] = Field(default_factory=dict)

    # Tenant ID for isolation (optional, set by ToolLoader)
    tenant_id: Optional[str] = None

    # Rate limiting (requests per minute)
    rate_limit: Optional[int] = None

    class Config:
        """Pydantic config"""
        arbitrary_types_allowed = True

    @abstractmethod
    def _run(
        self,
        *args: Any,
        run_manager: Optional[CallbackManagerForToolRun] = None,
        **kwargs: Any,
    ) -> Any:
        """
        Synchronous tool execution (required by BaseTool).

        Most AgentHub tools should implement _arun instead for async execution.
        """
        raise NotImplementedError("This tool only supports async execution")

    @abstractmethod
    async def _arun(
        self,
        *args: Any,
        run_manager: Optional[AsyncCallbackManagerForToolRun] = None,
        **kwargs: Any,
    ) -> Any:
        """
        Asynchronous tool execution.

        All AgentHub tools should implement this method.
        """
        pass

    def validate_config(self) -> bool:
        """
        Validate tool configuration.

        Override this method to add custom validation logic.

        Returns:
            True if configuration is valid

        Raises:
            ValueError: If configuration is invalid
        """
        return True

    async def check_rate_limit(self) -> bool:
        """
        Check if rate limit is exceeded.

        Returns:
            True if within rate limit, False if exceeded
        """
        if not self.rate_limit or not self.tenant_id:
            return True

        from app.core.cache import get_cached, increment_counter

        # Use counter with 1-minute window
        cache_key = f"tool_rate_limit:{self.name}"
        count = await increment_counter(self.tenant_id, cache_key, amount=1, ttl=60)

        return count <= self.rate_limit

    def get_config_value(self, key: str, default: Any = None) -> Any:
        """
        Get value from tool configuration.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value
        """
        return self.config.get(key, default)


class HTTPToolInput(AgentHubToolInput):
    """Input schema for HTTP-based tools"""
    url: str = Field(..., description="URL to fetch")
    method: str = Field(default="GET", description="HTTP method")
    headers: Optional[Dict[str, str]] = Field(default=None, description="HTTP headers")
    params: Optional[Dict[str, Any]] = Field(default=None, description="Query parameters")


class RAGToolInput(AgentHubToolInput):
    """Input schema for RAG (Retrieval-Augmented Generation) tools"""
    query: str = Field(..., description="Search query")
    top_k: int = Field(default=5, description="Number of documents to retrieve")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Metadata filters")
