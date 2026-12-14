"""Shared fixtures for database integration tests."""

import os
from collections.abc import AsyncGenerator

import pytest_asyncio
from dotenv import find_dotenv, load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from foundry_ai.core.database.base import Base

# Load test environment variables BEFORE any other imports
load_dotenv(find_dotenv(".env.test", usecwd=True), override=True)

# NOTE: Do NOT set NVIDIA_API_KEY or NVIDIA_MODEL here - tests need to control these
# Only set GENERATION_ENABLED and GENERATION_PROVIDER to enable generation
os.environ.setdefault("GENERATION_ENABLED", "true")
os.environ.setdefault("GENERATION_PROVIDER", "nvidia")


def _get_test_database_url() -> str:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        raise RuntimeError("TEST_DATABASE_URL must be set")

    return url


TEST_DATABASE_URL = _get_test_database_url()

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is missing. Check your .env.test file.")


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables() -> None:
    """Create all tables in the test database before running tests."""
    engine = create_async_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    """Provide a database session isolated by an outer transaction."""

    engine = create_async_engine(
        TEST_DATABASE_URL,
        pool_pre_ping=True,
    )
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            try:
                yield session
            finally:
                await session.close()
                await transaction.rollback()

    await engine.dispose()
