"""
Test configuration and fixtures

Provides:
- TestClient for FastAPI app testing
- In-memory SQLite database for tests (Testcontainers requires Docker)
- Database session fixtures
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.models import Base
from app.core.database import get_db


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """
    Create async SQLite engine for testing.
    Function-scoped: fresh database for each test.
    """
    # Use SQLite in-memory database for tests
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine):
    """
    Create a fresh database session for each test.
    """
    AsyncTestSession = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with AsyncTestSession() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def async_client(db_session):
    """
    Async HTTP client for testing FastAPI endpoints.
    Overrides get_db dependency to use test database.
    """
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def user_token(async_client):
    """
    Create a regular user and return their JWT token.
    """
    # Register user
    await async_client.post(
        "/api/auth/register",
        json={
            "name": "Regular User",
            "email": "user@example.com",
            "password": "UserP@ssw0rd123"
        }
    )
    
    # Login and get token
    login_response = await async_client.post(
        "/api/auth/login",
        json={
            "email": "user@example.com",
            "password": "UserP@ssw0rd123"
        }
    )
    
    return login_response.json()["access_token"]


@pytest_asyncio.fixture
async def admin_token(async_client, db_session):
    """
    Create an admin user and return their JWT token.
    """
    from app.repositories.user_repository import UserRepository
    from app.core.security import hash_password
    
    # Create admin user directly in database (bypass registration which defaults to 'user' role)
    user_repo = UserRepository(db_session)
    await user_repo.create(
        name="Admin User",
        email="admin@example.com",
        password_hash=hash_password("AdminP@ssw0rd123"),
        role="admin"
    )
    await db_session.commit()
    
    # Login as admin
    login_response = await async_client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "AdminP@ssw0rd123"
        }
    )
    
    return login_response.json()["access_token"]
