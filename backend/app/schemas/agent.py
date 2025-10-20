"""Pydantic schemas for agent configuration entities"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


class AgentConfigBase(BaseModel):
    """Base schema for agent configuration"""
    name: str = Field(..., min_length=1, max_length=255, description="Agent name")
    llm_provider: str = Field(..., description="LLM provider (openai, google, anthropic)")
    llm_model: str = Field(..., description="Model name (gpt-4, gemini-pro, claude-3-opus)")
    system_prompt: str = Field(..., min_length=1, description="System prompt for the agent")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="LLM temperature")
    max_tokens: int = Field(default=2000, ge=1, le=32000, description="Maximum tokens for response")
    memory_config: Dict[str, Any] = Field(default_factory=dict, description="Memory configuration")
    tool_ids: List[UUID] = Field(default_factory=list, description="List of tool IDs enabled for this agent")

    @field_validator("llm_provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        allowed_providers = {"openai", "google", "anthropic"}
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {allowed_providers}")
        return v.lower()


class AgentConfigCreate(AgentConfigBase):
    """Schema for creating agent configuration"""
    pass


class AgentConfigUpdate(BaseModel):
    """Schema for updating agent configuration"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    system_prompt: Optional[str] = Field(default=None, min_length=1)
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, ge=1, le=32000)
    memory_config: Optional[Dict[str, Any]] = None
    tool_ids: Optional[List[UUID]] = None

    @field_validator("llm_provider")
    @classmethod
    def validate_provider(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        allowed_providers = {"openai", "google", "anthropic"}
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {allowed_providers}")
        return v.lower()


class AgentConfigResponse(AgentConfigBase):
    """Schema for agent configuration response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TenantResponse(BaseModel):
    """Schema for tenant response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    domain: Optional[str]
    is_active: bool
    settings: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
