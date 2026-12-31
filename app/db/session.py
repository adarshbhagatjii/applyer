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
from sqlalchemy import inspect, text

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
        else:
            await conn.run_sync(_migrate_user_ownership)


def _migrate_user_ownership(sync_conn) -> None:
    """Apply additive PostgreSQL ownership constraints without dropping records."""
    inspector = inspect(sync_conn)
    existing_tables = set(inspector.get_table_names())
    for table in ("user_profiles", "applications"):
        if table in existing_tables and "user_id" not in {
            column["name"] for column in inspector.get_columns(table)
        }:
            sync_conn.execute(text(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER"))

    sync_conn.execute(
        text(
            """
            UPDATE user_profiles AS profile
            SET user_id = account.id
            FROM users AS account
            WHERE profile.user_id IS NULL
              AND lower(profile.email) = lower(account.email)
            """
        )
    )
    sync_conn.execute(
        text(
            """
            UPDATE applications AS application
            SET user_id = COALESCE(
                account.id,
                (
                    SELECT profile.user_id
                    FROM user_profiles AS profile
                    WHERE lower(profile.email) = lower(application.user_email)
                      AND profile.user_id IS NOT NULL
                    LIMIT 1
                )
            )
            FROM users AS account
            WHERE application.user_id IS NULL
              AND lower(application.user_email) = lower(account.email)
            """
        )
    )
    sync_conn.execute(
        text(
            """
            UPDATE applications AS application
            SET user_id = profile.user_id
            FROM user_profiles AS profile
            WHERE application.user_id IS NULL
              AND lower(application.user_email) = lower(profile.email)
              AND profile.user_id IS NOT NULL
            """
        )
    )

    ownership_columns = {
        "user_profiles": "user_id",
        "applications": "user_id",
        "gmail_accounts": "user_id",
        "oauth_states": "user_id",
        "shared_jobs": "posted_by_user_id",
        "shared_job_reports": "user_id",
        "shared_job_applications": "user_id",
        "user_settings": "user_id",
        "user_api_keys": "user_id",
    }
    constraints = set()
    for table in ownership_columns:
        if table in existing_tables:
            constraints.update(
                (table, tuple(foreign_key["constrained_columns"]))
                for foreign_key in inspector.get_foreign_keys(table)
            )

    for table, column in ownership_columns.items():
        if table not in existing_tables:
            continue
        if (table, (column,)) not in constraints:
            constraint_name = f"fk_{table}_{column}_users"
            invalid_count = sync_conn.execute(
                text(
                    f"SELECT count(*) FROM {table} AS owned "
                    f"LEFT JOIN users AS account ON account.id = owned.{column} "
                    f"WHERE owned.{column} IS NOT NULL AND account.id IS NULL"
                )
            ).scalar_one()
            if invalid_count:
                raise RuntimeError(
                    f"Cannot add user ownership constraint for {table}.{column}: "
                    f"{invalid_count} rows reference missing users. Resolve ownership "
                    "before retrying startup; no records were deleted."
                )
            sync_conn.execute(
                text(
                    f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} "
                    f"FOREIGN KEY ({column}) REFERENCES users(id) ON DELETE CASCADE"
                )
            )

        index_name = f"ix_{table}_{column}"
        sync_conn.execute(
            text(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table} ({column})")
        )

    sync_conn.execute(
        text(
            "ALTER TABLE applications DROP CONSTRAINT IF EXISTS uq_application_per_job"
        )
    )
    application_constraints = {
        constraint["name"]
        for constraint in inspector.get_unique_constraints("applications")
    }
    if "uq_application_per_job_and_send_mode" not in application_constraints:
        sync_conn.execute(
            text(
                "ALTER TABLE applications ADD CONSTRAINT "
                "uq_application_per_job_and_send_mode "
                "UNIQUE (user_email, company, job_title, hr_email, is_dry_run)"
            )
        )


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
