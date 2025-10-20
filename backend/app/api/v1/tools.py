"""REST API endpoints for tool management"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_tenant
from app.models.tool import ToolConfig, TenantToolPermission
from app.schemas.tool import (
    ToolConfigResponse,
    TenantToolPermissionResponse,
    TenantToolPermissionUpdate,
    ToolWithPermission,
)


router = APIRouter()


@router.get("/tools", response_model=List[ToolWithPermission])
async def list_tools(
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    List all available tools with tenant permission status.

    Returns:
        List of tools with permission information
    """
    # Get all tools
    tools_result = await db.execute(select(ToolConfig).order_by(ToolConfig.name))
    tools = tools_result.scalars().all()

    # Get tenant permissions
    permissions_result = await db.execute(
        select(TenantToolPermission)
        .where(TenantToolPermission.tenant_id == UUID(tenant_id))
    )
    permissions = {p.tool_id: p for p in permissions_result.scalars().all()}

    # Combine tool data with permissions
    response = []
    for tool in tools:
        permission = permissions.get(tool.id)
        response.append(ToolWithPermission(
            tool=ToolConfigResponse.model_validate(tool),
            permission=TenantToolPermissionResponse.model_validate(permission) if permission else None,
            is_enabled=permission.is_enabled if permission else False,
            rate_limit=permission.rate_limit if permission else None,
        ))

    return response


@router.get("/tools/permissions", response_model=List[TenantToolPermissionResponse])
async def list_tool_permissions(
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    List tool permissions for the authenticated tenant.

    Returns:
        List of tenant tool permission objects
    """
    result = await db.execute(
        select(TenantToolPermission)
        .where(TenantToolPermission.tenant_id == UUID(tenant_id))
        .order_by(TenantToolPermission.created_at.desc())
    )
    permissions = result.scalars().all()

    return permissions


@router.get("/tools/{tool_id}", response_model=ToolConfigResponse)
async def get_tool(
    tool_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific tool configuration by ID.

    Path Parameters:
        tool_id: Tool configuration UUID

    Returns:
        Tool configuration object

    Raises:
        404: Tool not found
    """
    result = await db.execute(
        select(ToolConfig).where(ToolConfig.id == tool_id)
    )
    tool = result.scalar_one_or_none()

    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool not found"
        )

    return tool


@router.patch("/tools/permissions/{tool_id}", response_model=TenantToolPermissionResponse)
async def update_tool_permission(
    tool_id: UUID,
    permission_data: TenantToolPermissionUpdate,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Update tool permission for the authenticated tenant.

    Path Parameters:
        tool_id: Tool configuration UUID

    Request Body:
        TenantToolPermissionUpdate schema

    Returns:
        Updated or created tenant tool permission object

    Raises:
        404: Tool not found
    """
    # Verify tool exists
    tool_result = await db.execute(
        select(ToolConfig).where(ToolConfig.id == tool_id)
    )
    tool = tool_result.scalar_one_or_none()

    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool not found"
        )

    # Get or create permission
    permission_result = await db.execute(
        select(TenantToolPermission)
        .where(
            and_(
                TenantToolPermission.tenant_id == UUID(tenant_id),
                TenantToolPermission.tool_id == tool_id,
            )
        )
    )
    permission = permission_result.scalar_one_or_none()

    if permission:
        # Update existing permission
        update_data = permission_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(permission, field, value)
    else:
        # Create new permission
        permission = TenantToolPermission(
            tenant_id=UUID(tenant_id),
            tool_id=tool_id,
            is_enabled=permission_data.is_enabled if permission_data.is_enabled is not None else True,
            rate_limit=permission_data.rate_limit,
        )
        db.add(permission)

    await db.commit()
    await db.refresh(permission)

    return permission


@router.delete("/tools/permissions/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool_permission(
    tool_id: UUID,
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Remove tool permission (disable tool for tenant).

    Path Parameters:
        tool_id: Tool configuration UUID

    Returns:
        204 No Content on success

    Raises:
        404: Permission not found
    """
    result = await db.execute(
        select(TenantToolPermission)
        .where(
            and_(
                TenantToolPermission.tenant_id == UUID(tenant_id),
                TenantToolPermission.tool_id == tool_id,
            )
        )
    )
    permission = result.scalar_one_or_none()

    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool permission not found"
        )

    await db.delete(permission)
    await db.commit()

    return None
