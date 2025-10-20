"""API v1 router aggregation"""

from fastapi import APIRouter

from app.api.v1 import chat, conversations, tenants, agents, tools


api_router = APIRouter()

# Include all v1 endpoints
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(conversations.router, tags=["conversations"])
api_router.include_router(tenants.router, tags=["tenants"])
api_router.include_router(agents.router, tags=["agents"])
api_router.include_router(tools.router, tags=["tools"])
