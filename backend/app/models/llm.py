"""Tenant LLM configuration model"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class TenantLLMConfig(BaseModel):
    """
    Tenant LLM configuration storing per-tenant LLM provider credentials.

    API keys are encrypted before storage.
    """

    __tablename__ = "tenant_llm_configs"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider = Column(
        String(50), nullable=False, index=True
    )  # openai, gemini, openrouter
    api_key = Column(String(255), nullable=False)  # Encrypted
    base_url = Column(String(255), nullable=True)
    default_model = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    priority = Column(Integer, default=1, nullable=False)  # For failover ordering

    # Relationships
    tenant = relationship("Tenant", back_populates="llm_configs")

    def __repr__(self):
        return f"<TenantLLMConfig(id={self.id}, tenant_id={self.tenant_id}, provider={self.provider})>"
