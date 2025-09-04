"""
Test configuration for MongoDB mock setup
"""

import os
import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from app.core.tags import RouteTags
from app.sample_module.apis import router as sample_router
from app.users.apis import router as users_router
from app.events.apis import router as events_router
from app.admin.apis import router as admin_router


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Set up test environment variables"""
    # Set a test JWT secret
    os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-testing-only"

    yield
    # Cleanup
    if "JWT_SECRET_KEY" in os.environ:
        del os.environ["JWT_SECRET_KEY"]


@pytest.fixture(scope="session")
def test_app():
    """Create a test app without rate limiting"""
    # Create a new FastAPI app for testing without rate limiting
    from fastapi.responses import ORJSONResponse

    test_app = FastAPI(
        title="Behemoth FastAPI Test",
        default_response_class=ORJSONResponse,
        docs_url=None,  # Disable docs in tests
        redoc_url=None,
    )

    # Include routers without rate limiting dependencies
    tags = RouteTags()
    test_app.include_router(sample_router, tags=[tags.SAMPLE])
    test_app.include_router(users_router)
    test_app.include_router(events_router)
    test_app.include_router(admin_router)

    # Add health endpoint
    @test_app.get("/health", include_in_schema=False)
    async def health():
        return {"status": "Ok!", "database": "MongoDB", "logo_url": "/static/logo.svg"}

    return test_app


@pytest.fixture(scope="session")
def test_client(test_app):
    """Create a test client for the FastAPI app"""
    return TestClient(test_app)


@pytest.fixture(scope="function")
def clean_database():
    """Clean the mock database before each test"""
    # The mock database is in-memory, so it's automatically clean for each test
    # This fixture is here for consistency and future use
    yield
    # Cleanup if needed
