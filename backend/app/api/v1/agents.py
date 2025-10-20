"""REST API endpoints for agent configuration management"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_tenant
from app.models.agent import AgentConfig
from app.schemas.agent import AgentConfigCreate, AgentConfigUpdate, AgentConfigResponse
from app.services.agent_loader import AgentLoader


router = APIRouter()


@router.get("/agents", response_model=List[AgentConfigResponse])
async def list_agents(
    skip: int = 0,
    limit: int = 100,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    List all agent configurations for the authenticated tenant.

    Query Parameters:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return (max: 100)

    Returns:
        List of agent configuration objects
    """
    if limit > 100:
        limit = 100

    result = await db.execute(
        select(AgentConfig)
        .where(AgentConfig.tenant_id == UUID(tenant_id))
        .order_by(AgentConfig.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    agents = result.scalars().all()

    return agents


@router.post("/agents", response_model=AgentConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentConfigCreate,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new agent configuration.

    Request Body:
        AgentConfigCreate schema with all required fields

    Returns:
        Created agent configuration object

    Raises:
        400: Invalid data
    """
    # Create new agent
    agent = AgentConfig(
        tenant_id=UUID(tenant_id),
        name=agent_data.name,
        llm_provider=agent_data.llm_provider,
        llm_model=agent_data.llm_model,
        system_prompt=agent_data.system_prompt,
        temperature=agent_data.temperature,
        max_tokens=agent_data.max_tokens,
        memory_config=agent_data.memory_config,
        tool_ids=agent_data.tool_ids,
    )

    db.add(agent)
    await db.commit()
    await db.refresh(agent)

    return agent


@router.get("/agents/{agent_id}", response_model=AgentConfigResponse)
async def get_agent(
    agent_id: UUID,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific agent configuration by ID.

    Path Parameters:
        agent_id: Agent configuration UUID

    Returns:
        Agent configuration object

    Raises:
        404: Agent not found or access denied
    """
    result = await db.execute(
        select(AgentConfig)
        .where(AgentConfig.id == agent_id)
        .where(AgentConfig.tenant_id == UUID(tenant_id))
    )
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent configuration not found or access denied"
        )

    return agent


@router.patch("/agents/{agent_id}", response_model=AgentConfigResponse)
async def update_agent(
    agent_id: UUID,
    agent_data: AgentConfigUpdate,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Update an existing agent configuration.

    Path Parameters:
        agent_id: Agent configuration UUID

    Request Body:
        AgentConfigUpdate schema with fields to update

    Returns:
        Updated agent configuration object

    Raises:
        404: Agent not found or access denied
    """
    # Get existing agent
    result = await db.execute(
        select(AgentConfig)
        .where(AgentConfig.id == agent_id)
        .where(AgentConfig.tenant_id == UUID(tenant_id))
    )
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent configuration not found or access denied"
        )

    # Update fields
    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)

    await db.commit()
    await db.refresh(agent)

    # Invalidate cache
    agent_loader = AgentLoader(db, UUID(tenant_id))
    await agent_loader.invalidate_cache(agent_id)

    return agent


@router.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete an agent configuration (soft delete by deactivating).

    Path Parameters:
        agent_id: Agent configuration UUID

    Returns:
        204 No Content on success

    Raises:
        404: Agent not found or access denied
    """
    # Get existing agent
    result = await db.execute(
        select(AgentConfig)
        .where(AgentConfig.id == agent_id)
        .where(AgentConfig.tenant_id == UUID(tenant_id))
    )
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent configuration not found or access denied"
        )

    # Delete agent (hard delete - change to soft delete if needed)
    await db.delete(agent)
    await db.commit()

    # Invalidate cache
    agent_loader = AgentLoader(db, UUID(tenant_id))
    await agent_loader.invalidate_cache(agent_id)

    return None
