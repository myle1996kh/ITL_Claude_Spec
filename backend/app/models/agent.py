"""Agent configuration model"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Text, Float, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class AgentConfig(BaseModel):
    """
    Agent configuration model defining AI agent behavior and capabilities.

    Agents are configured per-tenant with LLM settings, tools, and memory strategies.
    """

    __tablename__ = "agent_configs"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    llm_provider = Column(String(50), nullable=False)  # openai, gemini, openrouter
    llm_model = Column(String(100), nullable=False)
    system_prompt = Column(Text, nullable=False)
    temperature = Column(Float, default=0.7, nullable=False)
    max_tokens = Column(Integer, default=2000, nullable=False)
    memory_config = Column(JSON, default=dict, nullable=False)
    tool_ids = Column(JSON, default=list, nullable=False)  # List of enabled tool UUIDs
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="agent_configs")
    conversations = relationship("Conversation", back_populates="agent_config")

    def __repr__(self):
        return f"<AgentConfig(id={self.id}, name={self.name}, tenant_id={self.tenant_id})>"
