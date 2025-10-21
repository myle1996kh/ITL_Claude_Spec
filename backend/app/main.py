"""FastAPI application initialization"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import close_db
from app.core.cache import close_redis

# Create FastAPI application
app = FastAPI(
    title="AgentHub API",
    description="Multi-tenant AI agent platform API",
    version="0.1.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    pass  # Database and Redis connections are lazy-loaded


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await close_db()
    await close_redis()


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns:
        Status of application and dependencies
    """
    from app.core.database import engine
    from app.core.cache import get_redis

    health_status = {
        "status": "healthy",
        "database": "unknown",
        "redis": "unknown",
    }

    # Check database connection
    try:
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = f"disconnected: {str(e)}"
        health_status["status"] = "unhealthy"

    # Check Redis connection (optional - not required for basic functionality)
    try:
        redis = await get_redis()
        await redis.ping()
        health_status["redis"] = "connected"
    except Exception:
        health_status["redis"] = "not available (optional)"
        # Redis is optional, so don't mark as unhealthy

    return health_status


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AgentHub API",
        "version": "0.1.0",
        "docs": "/docs" if settings.DEBUG else "disabled",
    }


# Import and include routers
from app.api.v1.router import api_router
app.include_router(api_router, prefix="/v1")

# Mount static files for widget
widget_dist_path = Path(__file__).parent.parent.parent / "frontend" / "widget" / "dist"
if widget_dist_path.exists():
    app.mount("/static", StaticFiles(directory=str(widget_dist_path)), name="static")
