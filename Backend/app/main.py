"""
FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import logging
from pathlib import Path

from app.config import settings, validate_startup_config
from app.database import init_db, close_db


# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress verbose logging from third-party libraries
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.pool').setLevel(logging.WARNING)
logging.getLogger('passlib').setLevel(logging.WARNING)
logging.getLogger('multipart.multipart').setLevel(logging.WARNING)
logging.getLogger('PIL').setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle events - startup và shutdown
    
    Note: Nếu init_db() thất bại, app sẽ crash ngay (intentional).
    Better to fail fast than run with broken database.
    """
    # Startup
    logger.info("="*60)
    logger.info("🚀 Starting SmartNote API (PostgreSQL-only)")
    logger.info("="*60)
    
    # Validate configuration (raises if invalid)
    validate_startup_config()
    
    # Initialize database (raises if connection fails)
    # This is intentional - app should NOT start without valid DB
    await init_db()
    
    # Create upload directory for local storage
    if settings.STORAGE_TYPE == "local":
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"📁 Upload directory: {upload_dir.absolute()}")
    
    # Start reminder scheduler
    from app.services.reminder_scheduler import reminder_scheduler
    reminder_scheduler.start()
    
    logger.info("="*60)
    logger.info("✅ SmartNote API is ready!")
    logger.info(f"📚 API Docs: http://localhost:8000/docs {'(enabled)' if settings.DEBUG else '(disabled - production mode)'}")
    logger.info("="*60)
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down SmartNote API...")
    reminder_scheduler.stop()
    await close_db()
    logger.info("✅ Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="🐘 PostgreSQL-powered note system với AI analysis, vector search, và full-text search",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,  # Only in DEBUG mode
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
)


# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Serve static files (cho local storage)
if settings.STORAGE_TYPE == "local":
    upload_dir = Path(settings.UPLOAD_DIR)
    if upload_dir.exists():
        app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Xử lý tất cả exceptions chưa được catch"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "Đã xảy ra lỗi không mong muốn. Vui lòng thử lại sau.",
            "details": str(exc) if settings.DEBUG else None
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information"""
    return {
        "message": "🐘 SmartNote API - PostgreSQL-powered intelligent notes",
        "version": settings.APP_VERSION,
        "database": "PostgreSQL 15+ with pgvector",
        "features": ["JSONB", "Vector Search", "Full-text Search", "AI Analysis"],
        "docs": "/docs" if settings.DEBUG else "disabled (production mode)",
        "health": "/health",
        "status": "operational"
    }


# Import và register routers
from app.api import auth, notes, tags, events, search, chat, finance, reports, reminders, notifications

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(notes.router, prefix="/api/notes", tags=["Notes"])
app.include_router(tags.router, prefix="/api/tags", tags=["Tags"])
app.include_router(events.router, prefix="/api/events", tags=["Events"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(finance.router, prefix="/api/finance", tags=["Finance"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(reminders.router, prefix="/api/reminders", tags=["Reminders"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )
