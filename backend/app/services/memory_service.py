"""Memory service for conversation history management with LangChain integration"""

from typing import List, Optional
from uuid import UUID

from langchain_community.chat_message_histories import PostgresChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Message
from app.core.cache import get_cached, set_cached
from app.core.config import settings


class MemoryService:
    """Service for managing conversation memory with PostgreSQL and Redis caching"""

    def __init__(self, db: AsyncSession, tenant_id: UUID, conversation_id: UUID):
        """
        Initialize memory service.

        Args:
            db: Database session
            tenant_id: Tenant ID for isolation
            conversation_id: Conversation ID
        """
        self.db = db
        self.tenant_id = tenant_id
        self.conversation_id = conversation_id
        self._cache_key = f"conversation_history:{conversation_id}"

    async def get_message_history(
        self, limit: Optional[int] = None, from_cache: bool = True
    ) -> List[BaseMessage]:
        """
        Get conversation message history.

        Args:
            limit: Maximum number of messages to return (most recent)
            from_cache: Whether to use cache (default: True)

        Returns:
            List of LangChain BaseMessage objects
        """
        # Try cache first if enabled
        if from_cache:
            cached_messages = await get_cached(str(self.tenant_id), self._cache_key)
            if cached_messages:
                messages = self._deserialize_messages(cached_messages)
                if limit:
                    return messages[-limit:]
                return messages

        # Load from database
        query = (
            select(Message)
            .where(Message.conversation_id == self.conversation_id)
            .order_by(Message.created_at.asc())
        )

        if limit:
            query = query.limit(limit)

        result = await self.db.execute(query)
        db_messages = result.scalars().all()

        # Convert to LangChain messages
        messages = []
        for msg in db_messages:
            messages.append(self._db_message_to_langchain(msg))

        # Cache for 5 minutes
        if messages:
            serialized = self._serialize_messages(messages)
            await set_cached(str(self.tenant_id), self._cache_key, serialized, ttl=300)

        return messages

    async def add_message(self, message: BaseMessage) -> Message:
        """
        Add message to conversation history.

        Args:
            message: LangChain BaseMessage to add

        Returns:
            Created Message model
        """
        # Create database message
        db_message = Message(
            conversation_id=self.conversation_id,
            role=self._get_message_role(message),
            content=message.content,
            tool_calls=getattr(message, "tool_calls", None),
            tool_call_id=getattr(message, "tool_call_id", None),
        )

        self.db.add(db_message)
        await self.db.flush()

        # Invalidate cache (will be refreshed on next get)
        from app.core.cache import delete_cached
        await delete_cached(str(self.tenant_id), self._cache_key)

        return db_message

    async def add_messages(self, messages: List[BaseMessage]) -> List[Message]:
        """
        Add multiple messages to conversation history.

        Args:
            messages: List of LangChain BaseMessages

        Returns:
            List of created Message models
        """
        db_messages = []
        for message in messages:
            db_message = Message(
                conversation_id=self.conversation_id,
                role=self._get_message_role(message),
                content=message.content,
                tool_calls=getattr(message, "tool_calls", None),
                tool_call_id=getattr(message, "tool_call_id", None),
            )
            self.db.add(db_message)
            db_messages.append(db_message)

        await self.db.flush()

        # Invalidate cache
        from app.core.cache import delete_cached
        await delete_cached(str(self.tenant_id), self._cache_key)

        return db_messages

    async def clear_history(self):
        """Clear all messages in the conversation"""
        from app.models.conversation import Message as MessageModel

        await self.db.execute(
            MessageModel.__table__.delete().where(
                MessageModel.conversation_id == self.conversation_id
            )
        )
        await self.db.flush()

        # Invalidate cache
        from app.core.cache import delete_cached
        await delete_cached(str(self.tenant_id), self._cache_key)

    def _db_message_to_langchain(self, db_message: Message) -> BaseMessage:
        """
        Convert database Message to LangChain BaseMessage.

        Args:
            db_message: Database Message model

        Returns:
            LangChain BaseMessage
        """
        role = db_message.role.lower()

        if role == "user":
            return HumanMessage(content=db_message.content)
        elif role == "assistant":
            msg = AIMessage(content=db_message.content)
            if db_message.tool_calls:
                msg.tool_calls = db_message.tool_calls
            return msg
        elif role == "system":
            return SystemMessage(content=db_message.content)
        elif role == "tool":
            # Tool response message
            msg = AIMessage(content=db_message.content)
            if db_message.tool_call_id:
                msg.tool_call_id = db_message.tool_call_id
            return msg
        else:
            # Default to HumanMessage
            return HumanMessage(content=db_message.content)

    def _get_message_role(self, message: BaseMessage) -> str:
        """
        Get role string from LangChain message.

        Args:
            message: LangChain BaseMessage

        Returns:
            Role string
        """
        if isinstance(message, HumanMessage):
            return "user"
        elif isinstance(message, AIMessage):
            return "assistant"
        elif isinstance(message, SystemMessage):
            return "system"
        else:
            return "user"

    def _serialize_messages(self, messages: List[BaseMessage]) -> List[dict]:
        """
        Serialize LangChain messages for caching.

        Args:
            messages: List of BaseMessages

        Returns:
            List of message dictionaries
        """
        serialized = []
        for msg in messages:
            data = {
                "type": msg.__class__.__name__,
                "content": msg.content,
            }
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                data["tool_calls"] = msg.tool_calls
            if hasattr(msg, "tool_call_id") and msg.tool_call_id:
                data["tool_call_id"] = msg.tool_call_id
            serialized.append(data)
        return serialized

    def _deserialize_messages(self, data: List[dict]) -> List[BaseMessage]:
        """
        Deserialize cached messages to LangChain messages.

        Args:
            data: List of message dictionaries

        Returns:
            List of BaseMessages
        """
        messages = []
        for msg_data in data:
            msg_type = msg_data.get("type", "HumanMessage")
            content = msg_data.get("content", "")

            if msg_type == "HumanMessage":
                msg = HumanMessage(content=content)
            elif msg_type == "AIMessage":
                msg = AIMessage(content=content)
                if "tool_calls" in msg_data:
                    msg.tool_calls = msg_data["tool_calls"]
                if "tool_call_id" in msg_data:
                    msg.tool_call_id = msg_data["tool_call_id"]
            elif msg_type == "SystemMessage":
                msg = SystemMessage(content=content)
            else:
                msg = HumanMessage(content=content)

            messages.append(msg)

        return messages
