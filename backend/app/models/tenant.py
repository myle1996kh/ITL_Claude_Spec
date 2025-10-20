"""Tenant model - root of multi-tenant hierarchy"""
from sqlalchemy import Column, String, Boolean, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Tenant(BaseModel):
    """
    Tenant model representing an organization using AgentHub.

    Each tenant has isolated data and configurations.
    """

    __tablename__ = "tenants"

    name = Column(String(255), nullable=False)
    domain = Column(String(255), unique=True, nullable=True)
    api_key = Column(String(255), unique=True, nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    settings = Column(JSON, default=dict, nullable=False)

    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    agent_configs = relationship(
        "AgentConfig", back_populates="tenant", cascade="all, delete-orphan"
    )
    llm_configs = relationship(
        "TenantLLMConfig", back_populates="tenant", cascade="all, delete-orphan"
    )
    tool_permissions = relationship(
        "TenantToolPermission", back_populates="tenant", cascade="all, delete-orphan"
    )
    knowledge_documents = relationship(
        "KnowledgeDocument", back_populates="tenant", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Tenant(id={self.id}, name={self.name}, domain={self.domain})>"
