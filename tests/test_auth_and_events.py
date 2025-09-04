import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_signup_and_login(test_client: AsyncClient):
    # Signup
    resp = await test_client.post(
        "/users/signup",
        json={
            "email": "alice@example.com",
            "password": "supersecure",
            "full_name": "Alice",
        },
    )
    assert resp.status_code == 201, resp.text

    # Login
    resp = await test_client.post(
        "/users/login",
        json={"email": "alice@example.com", "password": "supersecure"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    assert token


@pytest.mark.anyio
async def test_event_crud_flow(test_client: AsyncClient):
    # Create user and login
    await test_client.post(
        "/users/signup",
        json={
            "email": "bob@example.com",
            "password": "supersecure",
            "full_name": "Bob",
        },
    )
    login = await test_client.post(
        "/users/login",
        json={"email": "bob@example.com", "password": "supersecure"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create event
    create = await test_client.post(
        "/events",
        json={
            "title": "Conference",
            "description": "Tech conf",
            "date": "2025-12-01",
            "location": "NYC",
        },
        headers=headers,
    )
    assert create.status_code == 201, create.text
    event_id = create.json()["data"]["id"]

    # Add task
    t = await test_client.post(
        f"/events/{event_id}/tasks",
        json={"title": "Book venue", "description": "Call hotel"},
        headers=headers,
    )
    assert t.status_code == 201, t.text
    task_id = t.json()["data"]["id"]

    # List my events with search
    lst = await test_client.get("/events", params={"q": "Conf"}, headers=headers)
    assert lst.status_code == 200
    assert lst.json()["meta"]["page"] == 1
    assert len(lst.json()["data"]) >= 1

    # Update event
    upd = await test_client.patch(
        f"/events/{event_id}",
        json={"location": "SF"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["location"] == "SF"

    # Update task
    ut = await test_client.patch(
        f"/events/{event_id}/tasks/{task_id}",
        json={"title": "Book venue", "description": "Email hotel"},
        headers=headers,
    )
    assert ut.status_code == 200
    assert ut.json()["data"]["description"] == "Email hotel"

    # Delete task
    dt = await test_client.delete(
        f"/events/{event_id}/tasks/{task_id}", headers=headers
    )
    assert dt.status_code == 200

    # Delete event
    de = await test_client.delete(f"/events/{event_id}", headers=headers)
    assert de.status_code == 200


