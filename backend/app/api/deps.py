"""Dependency injection for FastAPI endpoints"""
from typing import AsyncGenerator
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency that provides async database session.

    Usage:
        @router.get("/items")
        async def read_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_tenant(
    x_api_key: str = Header(..., description="Tenant API key"),
    db: AsyncSession = Depends(get_db),
) -> str:
    """
    Extract and validate tenant ID from API key header.

    Args:
        x_api_key: API key from X-API-Key header
        db: Database session

    Returns:
        Tenant UUID string

    Raises:
        HTTPException: If API key is invalid or tenant is inactive
    """
    # Import here to avoid circular dependency
    from app.models.tenant import Tenant

    # Query tenant by API key
    result = await db.execute(
        select(Tenant).where(Tenant.api_key == x_api_key)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if not tenant.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant account is deactivated",
        )

    return str(tenant.id)
