"""
FastAPI application entry point with production-ready error handling.
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import asyncio

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.core.exceptions import AppException
from app.api import auth, user, agents, chats, websocket
from app.services.redis_service import redis_service
from app.services.redis_pubsub import pubsub_manager
from app.services.enhanced_websocket_manager import enhanced_manager


# Setup logging
setup_logging(settings.LOG_LEVEL if hasattr(settings, 'LOG_LEVEL') else "INFO")
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events with proper initialization and cleanup."""
    logger.info(f"Starting {settings.PROJECT_NAME} (Instance: {settings.INSTANCE_ID})")
    
    try:
        # Initialize Redis connection
        await redis_service.connect()
        logger.info("Redis service connected")
        
        # Initialize Redis Pub/Sub
        await pubsub_manager.connect()
        logger.info("Redis Pub/Sub connected")
        
        # Initialize WebSocket manager with Pub/Sub
        await enhanced_manager.initialize_pubsub()
        logger.info("WebSocket manager initialized")
        
        # Start presence simulation in background
        from app.services.presence_manager import presence_manager
        asyncio.create_task(presence_manager.start_loop())
        logger.info("Presence manager started")
        
        # Seed starter agents
        from app.db.init_db import seed_starter_agents
        from app.db.session import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            await seed_starter_agents(db)
            
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}", exc_info=True)
        raise
    
    yield
    
    # Cleanup
    try:
        await pubsub_manager.disconnect()
        await redis_service.disconnect()
        logger.info(f"Shutting down {settings.PROJECT_NAME}")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)


# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Production-Ready Telegram-Like Group Chat System",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY
)

origins = ["*"] if settings.BACKEND_CORS_ORIGINS == "*" else settings.BACKEND_CORS_ORIGINS
# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Handle custom application exceptions."""
    logger.warning(
        f"Application exception: {exc.message}",
        extra={
            "status_code": exc.status_code,
            "details": exc.details,
            "path": request.url.path
        }
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            **exc.details
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    logger.warning(
        f"Validation error: {exc.errors()}",
        extra={"path": request.url.path}
    )
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error",
            "errors": exc.errors()
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unexpected errors."""
    logger.error(
        f"Unhandled exception: {str(exc)}",
        exc_info=True,
        extra={"path": request.url.path}
    )
    
    # Don't expose internal errors in production
    detail = str(exc) if settings.DEBUG else "Internal server error"
    
    return JSONResponse(
        status_code=500,
        content={"detail": detail},
    )


# Health check
@app.get("/health")
async def health_check():
    """
    Health check endpoint for load balancers and monitoring.
    Returns service status and connectivity information.
    """
    redis_status = "connected" if redis_service.enabled else "disabled"
    
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "instance_id": settings.INSTANCE_ID,
        "version": "1.0.0",
        "redis": redis_status,
        "debug": settings.DEBUG
    }


# Include routers
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(user.router, prefix=settings.API_V1_PREFIX)
app.include_router(agents.router, prefix=settings.API_V1_PREFIX)
app.include_router(chats.router, prefix=settings.API_V1_PREFIX)
app.include_router(websocket.router, prefix=settings.API_V1_PREFIX)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
