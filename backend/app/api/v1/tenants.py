"""REST API endpoints for tenant management"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_tenant
from app.models.tenant import Tenant
from app.schemas.agent import TenantResponse


router = APIRouter()


@router.get("/tenants/me", response_model=TenantResponse)
async def get_current_tenant_info(
    tenant_id: str = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """
    Get information about the authenticated tenant.

    Returns:
        Tenant object with configuration and settings

    Raises:
        404: Tenant not found (should not happen if authenticated)
    """
    result = await db.execute(
        select(Tenant).where(Tenant.id == UUID(tenant_id))
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )

    return tenant
