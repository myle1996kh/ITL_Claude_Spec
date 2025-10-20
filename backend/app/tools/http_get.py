"""HTTP GET tool for making web requests"""

import asyncio
from typing import Any, Optional, Dict, List
from urllib.parse import urlparse

import aiohttp
from langchain_core.callbacks import AsyncCallbackManagerForToolRun, CallbackManagerForToolRun

from app.tools.base import AgentHubBaseTool, HTTPToolInput


class HTTPGetTool(AgentHubBaseTool):
    """
    Tool for making HTTP GET requests.

    Features:
    - Domain whitelisting for security
    - Timeout configuration
    - Custom headers support
    - Rate limiting
    - HTML to text conversion
    """

    name: str = "http_get"
    description: str = """
    Fetch content from a URL using HTTP GET.

    Use this when you need to:
    - Retrieve data from web APIs
    - Fetch web page content
    - Download text or JSON data

    Input should be a valid URL (e.g., https://api.example.com/data)
    """
    args_schema = HTTPToolInput

    # Default configuration
    allowed_domains: List[str] = []
    timeout: int = 10
    max_response_size: int = 1024 * 1024  # 1MB

    def __init__(self, name: str = None, description: str = None, config: Dict[str, Any] = None, **kwargs):
        """
        Initialize HTTP GET tool.

        Args:
            name: Tool name (optional)
            description: Tool description (optional)
            config: Tool configuration from database
            **kwargs: Additional arguments
        """
        super().__init__(**kwargs)

        if name:
            self.name = name
        if description:
            self.description = description
        if config:
            self.config = config
            # Load configuration
            self.allowed_domains = config.get("allowed_domains", [])
            self.timeout = config.get("timeout", 10)
            self.max_response_size = config.get("max_response_size", 1024 * 1024)

        self.validate_config()

    def validate_config(self) -> bool:
        """Validate tool configuration"""
        if self.timeout <= 0:
            raise ValueError("Timeout must be positive")
        if self.max_response_size <= 0:
            raise ValueError("Max response size must be positive")
        return True

    def _run(
        self,
        url: str,
        run_manager: Optional[CallbackManagerForToolRun] = None,
        **kwargs: Any,
    ) -> str:
        """Sync execution not supported"""
        raise NotImplementedError("HTTPGetTool only supports async execution")

    async def _arun(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        run_manager: Optional[AsyncCallbackManagerForToolRun] = None,
    ) -> str:
        """
        Execute HTTP GET request.

        Args:
            url: URL to fetch
            method: HTTP method (default: GET)
            headers: Optional HTTP headers
            params: Optional query parameters
            run_manager: Callback manager

        Returns:
            Response text or error message
        """
        # Check rate limit
        if not await self.check_rate_limit():
            return "Error: Rate limit exceeded. Please try again later."

        # Validate domain
        if self.allowed_domains:
            parsed_url = urlparse(url)
            domain = parsed_url.netloc

            # Check if domain is whitelisted
            allowed = False
            for allowed_domain in self.allowed_domains:
                if domain == allowed_domain or domain.endswith(f".{allowed_domain}"):
                    allowed = True
                    break

            if not allowed:
                return f"Error: Domain '{domain}' is not in the allowed domains list: {self.allowed_domains}"

        # Make request
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                ) as response:
                    # Check response size
                    content_length = response.headers.get("Content-Length")
                    if content_length and int(content_length) > self.max_response_size:
                        return f"Error: Response size ({content_length} bytes) exceeds maximum allowed ({self.max_response_size} bytes)"

                    # Read response with size limit
                    content = await response.text()
                    if len(content) > self.max_response_size:
                        content = content[:self.max_response_size]
                        content += f"\n\n[Response truncated at {self.max_response_size} bytes]"

                    # Check status
                    if response.status >= 400:
                        return f"Error: HTTP {response.status} - {content[:500]}"

                    return content

        except asyncio.TimeoutError:
            return f"Error: Request timed out after {self.timeout} seconds"
        except aiohttp.ClientError as e:
            return f"Error: Request failed - {str(e)}"
        except Exception as e:
            return f"Error: Unexpected error - {str(e)}"
