"""Conversation and Message models for chat sessions"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Conversation(BaseModel):
    """
    Conversation model representing a chat session between user and agent.
    """

    __tablename__ = "conversations"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    agent_config_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agent_configs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_id = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    conversation_metadata = Column(JSON, default=dict, nullable=False)

    # Relationships
    tenant = relationship("Tenant")
    user = relationship("User", back_populates="conversations")
    agent_config = relationship("AgentConfig", back_populates="conversations")
    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan"
    )
    file_uploads = relationship(
        "FileUpload", back_populates="conversation", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Conversation(id={self.id}, user_id={self.user_id}, agent_config_id={self.agent_config_id})>"


class Message(BaseModel):
    """
    Message model representing individual messages within a conversation.

    Role can be: 'user', 'assistant', or 'system'
    """

    __tablename__ = "messages"

    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON, nullable=True)  # Store tool invocations
    tool_call_id = Column(String(255), nullable=True)
    message_metadata = Column(JSON, default=dict, nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, conversation_id={self.conversation_id}, role={self.role})>"
