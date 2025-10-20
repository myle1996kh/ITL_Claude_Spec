"""REST API endpoints for conversation management"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_current_tenant
from app.models.conversation import Conversation, Message
from app.schemas.conversation import (
    ConversationResponse,
    ConversationWithMessages,
    MessageResponse,
)


router = APIRouter()


@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    skip: int = 0,
    limit: int = 50,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    List all conversations for the authenticated tenant.

    Query Parameters:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return (max: 100)

    Returns:
        List of conversation objects
    """
    if limit > 100:
        limit = 100

    result = await db.execute(
        select(Conversation)
        .where(Conversation.tenant_id == UUID(tenant_id))
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
    )
    conversations = result.scalars().all()

    return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: UUID,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific conversation with its message history.

    Path Parameters:
        conversation_id: Conversation UUID

    Returns:
        Conversation object with messages array

    Raises:
        404: Conversation not found or access denied
    """
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
        .where(Conversation.tenant_id == UUID(tenant_id))
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or access denied"
        )

    return conversation


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: UUID,
    skip: int = 0,
    limit: int = 100,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Get messages for a specific conversation.

    Path Parameters:
        conversation_id: Conversation UUID

    Query Parameters:
        skip: Number of messages to skip
        limit: Maximum number of messages (max: 200)

    Returns:
        List of message objects ordered by creation time

    Raises:
        404: Conversation not found or access denied
    """
    if limit > 200:
        limit = 200

    # Verify conversation belongs to tenant
    conv_result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .where(Conversation.tenant_id == UUID(tenant_id))
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or access denied"
        )

    # Get messages
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    messages = result.scalars().all()

    return messages


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a conversation and all its messages.

    Path Parameters:
        conversation_id: Conversation UUID

    Returns:
        204 No Content on success

    Raises:
        404: Conversation not found or access denied
    """
    # Verify conversation belongs to tenant
    result = await db.execute(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .where(Conversation.tenant_id == UUID(tenant_id))
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or access denied"
        )

    # Delete conversation (cascade will delete messages)
    await db.delete(conversation)
    await db.commit()

    return None
