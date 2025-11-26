"""
Database connection và session management - PostgreSQL ONLY
"""
import logging
import ssl
from typing import AsyncGenerator
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from sqlalchemy import text

from app.config import settings

logger = logging.getLogger(__name__)

# Base class cho tất cả models
Base = declarative_base()


# Validate PostgreSQL URL
if not settings.DATABASE_URL.startswith(('postgresql://', 'postgresql+asyncpg://')):
    raise ValueError(
        f"❌ FATAL: SmartNote requires PostgreSQL 15+ with pgvector extension.\n"
        f"Current DATABASE_URL: {settings.DATABASE_URL}\n"
        f"SQLite is NOT supported due to JSONB, VECTOR, and full-text search requirements.\n"
        f"Please configure a valid PostgreSQL connection string."
    )


def parse_database_url_for_ssl(url: str) -> tuple[str, dict]:
    """
    Parse DATABASE_URL and extract SSL settings for asyncpg.
    
    asyncpg doesn't accept 'sslmode' in query string like psycopg2.
    It needs ssl=True in connect_args.
    
    Args:
        url: Original DATABASE_URL (may contain ?sslmode=require)
        
    Returns:
        tuple: (cleaned_url_without_sslmode, connect_args_dict)
        
    Example:
        >>> url = "postgresql+asyncpg://user:pass@host/db?sslmode=require"
        >>> clean_url, args = parse_database_url_for_ssl(url)
        >>> # clean_url = "postgresql+asyncpg://user:pass@host/db"
        >>> # args = {"ssl": True}
    """
    parsed = urlparse(url)
    query_params = parse_qs(parsed.query)
    
    # Extract sslmode from query string
    sslmode = query_params.pop('sslmode', [''])[0]
    
    # Rebuild URL without sslmode
    new_query = urlencode(query_params, doseq=True)
    cleaned_url = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))
    
    # Build connect_args for asyncpg
    connect_args = {}
    
    if sslmode in ('require', 'prefer', 'allow', 'verify-ca', 'verify-full'):
        # asyncpg requires ssl=True or ssl=SSLContext
        # For most hosted PostgreSQL (Neon, Supabase, Railway), ssl=True is enough
        connect_args['ssl'] = True
        logger.info(f"🔒 SSL enabled for PostgreSQL connection (sslmode={sslmode})")
    
    return cleaned_url, connect_args


# Parse SSL settings from DATABASE_URL (for Neon, Supabase, Railway...)
database_url, connect_args = parse_database_url_for_ssl(settings.DATABASE_URL)

# Tạo async engine - PostgreSQL ONLY
if settings.DEBUG:
    # Development: NullPool (no pooling, each request gets new connection)
    engine = create_async_engine(
        database_url,
        echo=False,  # Disable verbose SQL logging (too noisy in console)
        pool_pre_ping=True,
        poolclass=NullPool,
        connect_args=connect_args,  # SSL configuration for asyncpg
    )
else:
    # Production: Default AsyncAdaptedQueuePool with proper sizing
    engine = create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
        pool_size=20,  # Max connections in pool
        max_overflow=10,  # Additional connections when pool is full
        pool_recycle=3600,  # Recycle connections after 1 hour
        pool_timeout=30,  # Timeout for getting connection from pool
        connect_args=connect_args,  # SSL configuration for asyncpg
    )


# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Không expire objects sau commit
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency để lấy database session
    
    Yields:
        AsyncSession: Database session
        
    Example:
        @app.get("/notes")
        async def get_notes(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    Khởi tạo database - PostgreSQL ONLY
    
    Requirements:
    - PostgreSQL 15+ 
    - pgvector extension: CREATE EXTENSION vector;
    - JSONB support (built-in PostgreSQL)
    - Full-text search (GIN/GiST indexes)
    
    Raises:
        RuntimeError: If connection fails (app will crash - this is intentional)
    """
    try:
        # Test connection
        async with engine.begin() as conn:
            # Import models để Base biết về chúng
            from app.models import User, UserAuth, Note, Tag, NoteTag, NoteEvent, NoteFinance, ChatSession, ChatMessage, AIInsight  # noqa
            
            # Verify PostgreSQL version
            result = await conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"📊 PostgreSQL version: {version.split(',')[0] if version else 'unknown'}")
            
            # Verify pgvector extension
            result = await conn.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'"))
            if not result.scalar():
                logger.error("❌ pgvector extension NOT found!")
                logger.error("   Run: psql -d smartnote -c 'CREATE EXTENSION vector;'")
                raise RuntimeError("pgvector extension is required but not installed")
            else:
                logger.info("✅ pgvector extension enabled")
            
            # Create tables in DEBUG mode only (production uses Alembic)
            if settings.DEBUG:
                logger.info("🔨 Creating database tables (DEBUG mode)...")
                await conn.run_sync(Base.metadata.create_all)
                logger.info("✅ Database tables ready")
        
        # Success message
        db_info = settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else 'localhost'
        logger.info(f"🐘 PostgreSQL connected: {db_info}")
        logger.info("✨ SmartNote requires PostgreSQL • Connected successfully")
        
    except Exception as e:
        logger.error("="*60)
        logger.error("❌ FATAL: PostgreSQL connection failed!")
        logger.error(f"   Error: {str(e)}")
        logger.error("")
        logger.error("💡 Troubleshooting steps:")
        logger.error("   1. Check PostgreSQL is running:")
        logger.error("      → pg_isready")
        logger.error("   2. Verify DATABASE_URL in .env:")
        logger.error("      → postgresql+asyncpg://user:pass@host:port/dbname")
        logger.error("   3. Ensure database exists:")
        logger.error("      → createdb smartnote")
        logger.error("   4. Install pgvector extension:")
        logger.error("      → psql -d smartnote -c 'CREATE EXTENSION vector;'")
        logger.error("="*60)
        raise RuntimeError(f"PostgreSQL connection failed: {str(e)}") from e


async def close_db():
    """Đóng database connections khi shutdown"""
    await engine.dispose()
    logger.info("✓ PostgreSQL connections closed gracefully")
