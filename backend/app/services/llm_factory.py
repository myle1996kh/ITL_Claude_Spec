"""LLM provider factory for creating chat model instances"""

from typing import Optional
from uuid import UUID

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_anthropic import ChatAnthropic
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm import TenantLLMConfig
from app.core.security import decrypt_api_key


class LLMFactory:
    """Factory for creating LLM chat model instances based on provider and tenant configuration"""

    @staticmethod
    async def create_chat_model(
        provider: str,
        model: str,
        temperature: float,
        max_tokens: int,
        tenant_id: UUID,
        db: AsyncSession,
        streaming: bool = True,
    ):
        """
        Create a chat model instance for the specified provider.

        Args:
            provider: LLM provider name (openai, google, anthropic)
            model: Model name (e.g., gpt-4, gemini-pro, claude-3-opus)
            temperature: Model temperature (0.0-2.0)
            max_tokens: Maximum tokens for response
            tenant_id: Tenant ID for credential lookup
            db: Database session
            streaming: Whether to enable streaming

        Returns:
            Chat model instance

        Raises:
            ValueError: If provider not supported or credentials not found
        """
        # Get tenant LLM credentials
        result = await db.execute(
            select(TenantLLMConfig)
            .where(TenantLLMConfig.tenant_id == tenant_id)
            .where(TenantLLMConfig.provider == provider.lower())
            .where(TenantLLMConfig.is_active == True)
            .order_by(TenantLLMConfig.priority.asc())
        )
        llm_config = result.scalar_one_or_none()

        if not llm_config:
            raise ValueError(
                f"No active LLM configuration found for tenant {tenant_id} and provider {provider}"
            )

        # Decrypt API key
        api_key = decrypt_api_key(llm_config.api_key_encrypted)

        # Create model instance based on provider
        provider_lower = provider.lower()

        if provider_lower == "openai":
            return ChatOpenAI(
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                openai_api_key=api_key,
                streaming=streaming,
            )

        elif provider_lower == "google":
            return ChatGoogleGenerativeAI(
                model=model,
                temperature=temperature,
                max_output_tokens=max_tokens,
                google_api_key=api_key,
                streaming=streaming,
            )

        elif provider_lower == "anthropic":
            return ChatAnthropic(
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                anthropic_api_key=api_key,
                streaming=streaming,
            )

        else:
            raise ValueError(
                f"Unsupported LLM provider: {provider}. Supported providers: openai, google, anthropic"
            )

    @staticmethod
    async def get_available_providers(tenant_id: UUID, db: AsyncSession) -> list[str]:
        """
        Get list of available LLM providers for a tenant.

        Args:
            tenant_id: Tenant ID
            db: Database session

        Returns:
            List of provider names
        """
        result = await db.execute(
            select(TenantLLMConfig.provider)
            .where(TenantLLMConfig.tenant_id == tenant_id)
            .where(TenantLLMConfig.is_active == True)
            .distinct()
        )
        providers = result.scalars().all()
        return list(providers)
