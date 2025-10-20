"""WebSocket chat endpoint for real-time agent conversations"""

import json
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.tenant import Tenant
from app.models.conversation import Conversation
from app.models.user import User
from app.services.agent_loader import AgentLoader
from app.services.orchestrator import AgentOrchestrator


router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, connection_id: str):
        """Accept and store WebSocket connection"""
        await websocket.accept()
        self.active_connections[connection_id] = websocket

    def disconnect(self, connection_id: str):
        """Remove WebSocket connection"""
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]

    async def send_message(self, connection_id: str, message: dict):
        """Send JSON message to specific connection"""
        if connection_id in self.active_connections:
            websocket = self.active_connections[connection_id]
            await websocket.send_json(message)


manager = ConnectionManager()


async def authenticate_websocket(
    websocket: WebSocket,
    api_key: Optional[str],
    db: AsyncSession,
) -> Optional[Tenant]:
    """
    Authenticate WebSocket connection via API key.

    Args:
        websocket: WebSocket connection
        api_key: API key from query parameter
        db: Database session

    Returns:
        Tenant if authenticated, None otherwise
    """
    if not api_key:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing API key")
        return None

    # Look up tenant by API key
    result = await db.execute(
        select(Tenant).where(Tenant.api_key == api_key)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid API key")
        return None

    if not tenant.is_active:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Tenant account deactivated")
        return None

    return tenant


@router.websocket("/ws/chat")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    api_key: Optional[str] = None,
    conversation_id: Optional[str] = None,
    agent_config_id: Optional[str] = None,
    user_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket endpoint for real-time chat with AI agent.

    Query Parameters:
        api_key: Tenant API key for authentication
        conversation_id: Optional existing conversation ID
        agent_config_id: Optional agent configuration ID (required if no conversation_id)
        user_id: Optional user ID for tracking

    Message Format (Client -> Server):
        {
            "type": "message",
            "content": "User message text"
        }

    Message Format (Server -> Client):
        {
            "type": "token",
            "content": "streaming token"
        }
        {
            "type": "complete",
            "conversation_id": "uuid",
            "message_id": "uuid"
        }
        {
            "type": "error",
            "message": "Error description"
        }
    """
    connection_id = str(uuid4())

    # Authenticate
    tenant = await authenticate_websocket(websocket, api_key, db)
    if not tenant:
        return

    await manager.connect(websocket, connection_id)

    try:
        # Get or create conversation
        conversation = None
        if conversation_id:
            # Load existing conversation
            result = await db.execute(
                select(Conversation)
                .where(Conversation.id == UUID(conversation_id))
                .where(Conversation.tenant_id == tenant.id)
            )
            conversation = result.scalar_one_or_none()

            if not conversation:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Conversation not found: {conversation_id}"
                })
                await websocket.close()
                return

        else:
            # Create new conversation
            if not agent_config_id:
                await websocket.send_json({
                    "type": "error",
                    "message": "agent_config_id required for new conversation"
                })
                await websocket.close()
                return

            # Load agent config to verify it exists
            agent_loader = AgentLoader(db, tenant.id)
            try:
                agent_config = await agent_loader.load_agent_config(UUID(agent_config_id))
            except ValueError as e:
                await websocket.send_json({
                    "type": "error",
                    "message": str(e)
                })
                await websocket.close()
                return

            # Get or create user if user_id provided
            user = None
            if user_id:
                result = await db.execute(
                    select(User)
                    .where(User.id == UUID(user_id))
                    .where(User.tenant_id == tenant.id)
                )
                user = result.scalar_one_or_none()

            # Create conversation
            conversation = Conversation(
                tenant_id=tenant.id,
                user_id=user.id if user else None,
                agent_config_id=UUID(agent_config_id),
                is_active=True,
                conversation_metadata={},
            )
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)

            # Send conversation created message
            await websocket.send_json({
                "type": "conversation_created",
                "conversation_id": str(conversation.id)
            })

        # Main message loop
        while True:
            # Receive message from client
            data = await websocket.receive_json()

            if data.get("type") != "message":
                continue

            user_message = data.get("content", "").strip()
            if not user_message:
                continue

            # Create orchestrator and run agent
            orchestrator = AgentOrchestrator(
                db=db,
                tenant_id=tenant.id,
                conversation_id=conversation.id,
                agent_config=conversation.agent_config,
            )

            # Stream response tokens
            try:
                async for token in orchestrator.run(user_message, stream=True):
                    await websocket.send_json({
                        "type": "token",
                        "content": token
                    })

                # Send completion message
                await websocket.send_json({
                    "type": "complete",
                    "conversation_id": str(conversation.id)
                })

            except Exception as e:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Agent error: {str(e)}"
                })

    except WebSocketDisconnect:
        manager.disconnect(connection_id)
    except Exception as e:
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"Server error: {str(e)}"
            })
        except:
            pass
        manager.disconnect(connection_id)
