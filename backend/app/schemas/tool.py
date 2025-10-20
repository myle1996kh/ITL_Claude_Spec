"""Pydantic schemas for tool configuration entities"""

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ToolConfigResponse(BaseModel):
    """Schema for tool configuration response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str
    tool_type: str
    config: Dict[str, Any]
    input_schema: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class TenantToolPermissionResponse(BaseModel):
    """Schema for tenant tool permission response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    tool_id: UUID
    is_enabled: bool
    rate_limit: Optional[int]
    tool: Optional[ToolConfigResponse] = None


class TenantToolPermissionUpdate(BaseModel):
    """Schema for updating tenant tool permissions"""
    is_enabled: Optional[bool] = Field(default=None, description="Enable or disable the tool")
    rate_limit: Optional[int] = Field(default=None, ge=0, description="Requests per minute (0 = unlimited)")


class ToolWithPermission(BaseModel):
    """Combined tool config with tenant permission"""
    tool: ToolConfigResponse
    permission: Optional[TenantToolPermissionResponse]
    is_enabled: bool = False
    rate_limit: Optional[int] = None
