"""
Database session management.

Provides async database session factory and initialization.
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import text

from app.config import settings


# Global engine and session factory
_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """
    Get or create the global async database engine.
    
    Returns:
        AsyncEngine instance.
    """
    global _engine
    
    if _engine is None:
        engine_options = {
            "echo": settings.debug,
            "hide_parameters": True,
        }
        if not settings.database_url.startswith("sqlite"):
            engine_options.update({
                "pool_pre_ping": True,
                "pool_size": 5,
                "max_overflow": 10,
            })

        _engine = create_async_engine(settings.database_url, **engine_options)
    
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Get or create the global async session factory.
    
    Returns:
        Async session factory.
    """
    global _async_session_factory
    
    if _async_session_factory is None:
        engine = get_engine()
        _async_session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    
    return _async_session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for FastAPI endpoints to get database session.
    
    Usage:
        @app.get("/endpoint")
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...
    
    Yields:
        AsyncSession that is automatically closed after request.
    """
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """
    Initialize database - create all tables.
    
    Should be called on application startup.
    """
    from app.db.models import Base
    
    engine = get_engine()
    
    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        if settings.database_url.startswith("sqlite"):
            def add_user_columns(sync_conn):
                for table in ("user_profiles", "applications"):
                    columns = {
                        row[1]
                        for row in sync_conn.execute(
                            text(f"PRAGMA table_info({table})")
                        ).fetchall()
                    }
                    if "user_id" not in columns:
                        sync_conn.execute(
                            text(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
                        )
            await conn.run_sync(add_user_columns)


async def close_db() -> None:
    """
    Close database connections.
    
    Should be called on application shutdown.
    """
    global _engine, _async_session_factory
    
    if _engine is not None:
        await _engine.dispose()
        _engine = None
    
    _async_session_factory = None
