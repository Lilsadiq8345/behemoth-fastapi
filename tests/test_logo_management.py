import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_logo_upload_and_management(test_client: AsyncClient):
    # Create admin user
    await test_client.post(
        "/users/signup",
        json={
            "email": "admin@example.com",
            "password": "supersecure",
            "full_name": "Admin User",
        },
    )

    # Login as admin
    login = await test_client.post(
        "/users/login",
        json={"email": "admin@example.com", "password": "supersecure"},
    )
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test get active logo (should return default)
    active_logo = await test_client.get("/admin/logo/active")
    assert active_logo.status_code == 200
    assert active_logo.json()["data"]["filename"] == "logo.svg"

    # Test list logos (should be empty initially)
    logos = await test_client.get("/admin/logos", headers=headers)
    assert logos.status_code == 200
    assert len(logos.json()["data"]) == 0

    # Test directory browsing
    directory = await test_client.get("/admin/directory", headers=headers)
    assert directory.status_code == 200
    assert "files" in directory.json()["data"]
    assert "directories" in directory.json()["data"]


@pytest.mark.anyio
async def test_logo_integration_in_responses(test_client: AsyncClient):
    # Create user and login
    await test_client.post(
        "/users/signup",
        json={
            "email": "user@example.com",
            "password": "supersecure",
            "full_name": "Test User",
        },
    )
    login = await test_client.post(
        "/users/login",
        json={"email": "user@example.com", "password": "supersecure"},
    )
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test that all API responses include logo_url
    # Health check
    health = await test_client.get("/health")
    assert health.status_code == 200
    assert "logo_url" in health.json()

    # Sample endpoint
    sample = await test_client.get("/sample")
    assert sample.status_code == 200
    assert "logo_url" in sample.json()

    # Create event
    event = await test_client.post(
        "/events",
        json={
            "title": "Test Event",
            "description": "Test Description",
            "date": "2025-12-01",
            "location": "Test Location",
        },
        headers=headers,
    )
    assert event.status_code == 201
    assert "logo_url" in event.json()

    # List events
    events = await test_client.get("/events", headers=headers)
    assert events.status_code == 200
    assert "logo_url" in events.json()
