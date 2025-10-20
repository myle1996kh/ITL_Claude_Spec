"""Pydantic schemas for conversation and message entities"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class MessageBase(BaseModel):
    """Base schema for message"""
    role: str = Field(..., description="Message role: user, assistant, system, or tool")
    content: str = Field(..., description="Message content")
    tool_calls: Optional[List[Dict[str, Any]]] = Field(default=None, description="Tool calls made by the agent")
    tool_call_id: Optional[str] = Field(default=None, description="Tool call ID for tool responses")


class MessageCreate(MessageBase):
    """Schema for creating a new message"""
    pass


class MessageResponse(MessageBase):
    """Schema for message response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationBase(BaseModel):
    """Base schema for conversation"""
    pass


class ConversationCreate(ConversationBase):
    """Schema for creating a new conversation"""
    user_id: Optional[UUID] = Field(default=None, description="Optional user ID to associate with conversation")
    agent_config_id: UUID = Field(..., description="Agent configuration to use for this conversation")
    conversation_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional conversation metadata")


class ConversationResponse(ConversationBase):
    """Schema for conversation response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    user_id: Optional[UUID]
    agent_config_id: UUID
    session_id: Optional[str]
    is_active: bool
    conversation_metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationWithMessages(ConversationResponse):
    """Schema for conversation with messages"""
    messages: List[MessageResponse] = Field(default_factory=list, description="Conversation message history")


class ChatRequest(BaseModel):
    """Schema for chat message request"""
    message: str = Field(..., min_length=1, max_length=10000, description="User message content")
    conversation_id: Optional[UUID] = Field(default=None, description="Existing conversation ID, creates new if not provided")
    agent_config_id: Optional[UUID] = Field(default=None, description="Agent config ID, required if conversation_id not provided")
    user_id: Optional[UUID] = Field(default=None, description="User ID for tracking")
    stream: bool = Field(default=True, description="Whether to stream response")


class ChatResponse(BaseModel):
    """Schema for chat message response"""
    conversation_id: UUID
    message: MessageResponse
    agent_message: MessageResponse
