"""Tool configuration and permission models"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Text, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class ToolConfig(BaseModel):
    """
    Tool configuration model defining available tools globally.

    Tools are registered here and then enabled per-tenant via TenantToolPermission.
    """

    __tablename__ = "tool_configs"

    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=False)
    tool_type = Column(String(50), nullable=False)  # http, rag, custom, etc.
    input_schema = Column(JSON, nullable=False)  # JSON Schema for inputs
    config = Column(JSON, default=dict, nullable=False)  # Tool-specific configuration
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    tenant_permissions = relationship(
        "TenantToolPermission", back_populates="tool", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<ToolConfig(id={self.id}, name={self.name}, tool_type={self.tool_type})>"


class TenantToolPermission(BaseModel):
    """
    Junction table controlling which tools each tenant can use.

    Includes per-tenant rate limits and enable/disable controls.
    """

    __tablename__ = "tenant_tool_permissions"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tool_configs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_enabled = Column(Boolean, default=True, nullable=False)
    rate_limit = Column(Integer, default=60, nullable=False)  # Calls per minute

    # Relationships
    tenant = relationship("Tenant", back_populates="tool_permissions")
    tool = relationship("ToolConfig", back_populates="tenant_permissions")

    def __repr__(self):
        return f"<TenantToolPermission(tenant_id={self.tenant_id}, tool_id={self.tool_id}, is_enabled={self.is_enabled})>"
