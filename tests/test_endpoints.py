"""
Test endpoints for the Event Management API
"""

import pytest
import uuid


class TestUserEndpoints:
    """Test user authentication endpoints"""

    def test_user_signup_and_login(self, test_client):
        """Test complete user signup and login flow"""
        # Test signup
        unique_email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
        signup_data = {
            "email": unique_email,
            "password": "testpass123",
            "full_name": "Test User",
        }

        response = test_client.post("/users/signup", json=signup_data)
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == unique_email
        assert data["role"] == "user"
        assert "id" in data

        # Test login
        login_data = {"email": unique_email, "password": "testpass123"}

        response = test_client.post("/users/login", json=login_data)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

        return data["access_token"]


class TestEventEndpoints:
    """Test event management endpoints"""

    def test_event_crud_flow(self, test_client):
        """Test complete event CRUD flow with tasks"""
        # First create a user and get token
        user_test = TestUserEndpoints()
        token = user_test.test_user_signup_and_login(test_client)

        headers = {"Authorization": f"Bearer {token}"}

        # Test create event
        event_data = {
            "title": "Test Event",
            "description": "Test event description",
            "date": "2024-12-31",
            "location": "Test Location",
        }

        response = test_client.post("/events", json=event_data, headers=headers)
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["title"] == "Test Event"
        event_id = data["data"]["id"]

        # Test list events
        response = test_client.get("/events", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["data"]["items"]) >= 1

        # Test get specific event
        response = test_client.get(f"/events/{event_id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "Test Event"

        # Test create task
        task_data = {"title": "Test Task", "description": "Test task description"}

        response = test_client.post(
            f"/events/{event_id}/tasks", json=task_data, headers=headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["title"] == "Test Task"
        task_id = data["data"]["id"]

        # Test list tasks
        response = test_client.get(f"/events/{event_id}/tasks", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["data"]["items"]) >= 1

        # Test update task
        update_task_data = {
            "title": "Updated Task",
            "description": "Updated task description",
        }

        response = test_client.patch(
            f"/events/{event_id}/tasks/{task_id}",
            json=update_task_data,
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "Updated Task"

        # Test delete task
        response = test_client.delete(
            f"/events/{event_id}/tasks/{task_id}", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

        # Test update event
        update_event_data = {
            "title": "Updated Event",
            "description": "Updated event description",
        }

        response = test_client.patch(
            f"/events/{event_id}", json=update_event_data, headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "Updated Event"

        # Test delete event
        response = test_client.delete(f"/events/{event_id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


class TestSearchAndFiltering:
    """Test search and filtering functionality"""

    def test_event_search_and_filtering(self, test_client):
        """Test event search and filtering"""
        # Create user and get token
        user_test = TestUserEndpoints()
        token = user_test.test_user_signup_and_login(test_client)

        headers = {"Authorization": f"Bearer {token}"}

        # Create multiple events
        events = [
            {
                "title": "Tech Conference 2024",
                "description": "Annual tech conference",
                "date": "2024-12-15",
                "location": "Niger State",
            },
            {
                "title": "Music Festival",
                "description": "Summer music festival",
                "date": "2024-08-20",
                "location": "Kontagora",
            },
        ]

        for event_data in events:
            response = test_client.post("/events", json=event_data, headers=headers)
            assert response.status_code == 201

        # Test search by title
        response = test_client.get("/events?search=tech", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["data"]["items"]) >= 1
        assert "tech" in data["data"]["items"][0]["title"].lower()

        # Test status filter
        response = test_client.get("/events?status_filter=upcoming", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        for item in data["data"]["items"]:
            assert item["status"] == "upcoming"

        # Test pagination
        response = test_client.get("/events?skip=0&limit=1", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["data"]["items"]) <= 1
        assert "total" in data["data"]
        assert "page" in data["data"]
        assert "pages" in data["data"]


class TestAdminEndpoints:
    """Test admin listing and status update"""

    def _create_admin_and_get_token(self, test_client) -> str:
        unique_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
        payload = {
            "email": unique_email,
            "password": "adminpass123",
            "full_name": "Admin User",
        }
        r = test_client.post("/users/create-admin", json=payload)
        assert r.status_code == 200
        login = test_client.post(
            "/users/login", json={"email": unique_email, "password": "adminpass123"}
        )
        assert login.status_code == 200
        return login.json()["access_token"]

    def test_admin_list_all_events_and_update_status(self, test_client):
        # Create a normal user and an event
        user_test = TestUserEndpoints()
        user_token = user_test.test_user_signup_and_login(test_client)
        user_headers = {"Authorization": f"Bearer {user_token}"}
        ev = test_client.post(
            "/events",
            json={
                "title": "Admin Can See Me",
                "description": "Event visible to admin",
                "date": "2025-01-10",
                "location": "HQ",
            },
            headers=user_headers,
        )
        assert ev.status_code == 201
        event_id = ev.json()["data"]["id"]

        # Create admin and list all events
        admin_token = self._create_admin_and_get_token(test_client)
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        resp = test_client.get(
            "/admin/events?search=admin&status_filter=upcoming&skip=0&limit=10",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["total"] >= 1

        # Admin updates status
        st = test_client.patch(
            f"/events/{event_id}/status",
            json={"status": "completed"},
            headers=admin_headers,
        )
        assert st.status_code == 200
        st_data = st.json()
        assert st_data["status"] == "success"
        assert st_data["data"]["status"] == "completed"


if __name__ == "__main__":
    pytest.main([__file__])
